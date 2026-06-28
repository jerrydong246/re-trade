"""Trade lifecycle: propose -> accept/decline -> deliver/hand off -> escrow ->
verify -> completed (or returned).

Once a trade is accepted, item(s) either get shipped to a Re-Trade hub
for a points fee, or are hand-carried there for free. The hub "verifies" the
hand-off (a mocked proof step — a real ops team would eventually drive this)
before ownership actually changes hands; if verification fails, everything
reverts instead of completing. No real shipping/courier integration exists —
the hub address is a deterministic fake string."""
from __future__ import annotations

import hashlib
from time import time

import config
from core.models import ListingStatus, Notification, Trade, TradeKind, TradeStatus
from core.points import spend_points
from core.storage import add_notification, add_trade, load_listings, load_trades, save_listings, update_trade
from core.trade_cycles import TradeLoop


def propose_direct_trade(offered_listing_id: str, requested_listing_id: str, proposer_id: str, note: str = "") -> Trade:
    trade = Trade(
        kind=TradeKind.DIRECT,
        offered_listing_id=offered_listing_id,
        requested_listing_id=requested_listing_id,
        proposer_id=proposer_id,
        note=note,
        status=TradeStatus.PROPOSED,
    )
    add_trade(trade)
    _mark_pending(offered_listing_id, requested_listing_id)
    _notify(_trade_parties(trade), "New trade proposal", note or "Someone proposed a trade for your item.", trade.id)
    return trade


def propose_loop_trade(loop: TradeLoop, proposer_id: str, note: str = "") -> Trade:
    trade = Trade(kind=TradeKind.LOOP, legs=list(loop.legs), proposer_id=proposer_id, note=note, status=TradeStatus.PROPOSED)
    add_trade(trade)
    _mark_pending(*[leg.listing_id for leg in loop.legs])
    _notify(_trade_parties(trade), "New trade loop proposal", note or "You're part of a multi-way trade loop.", trade.id)
    return trade


def respond_to_trade(trade: Trade, accept: bool, delivery_method: str = "handoff") -> Trade:
    if not accept:
        trade.status = TradeStatus.DECLINED
        update_trade(trade)
        _release_pending(trade)
        _notify(_trade_parties(trade), "Trade declined", "A trade proposal was declined.", trade.id)
        return trade

    trade.status = TradeStatus.AWAITING_DROPOFF
    trade.delivery_method = delivery_method
    trade.escrow_hub = assign_hub(trade.id)
    if delivery_method == "deliver":
        trade.delivery_fee_points = config.DELIVERY_FEE_POINTS
        spend_points(trade.proposer_id, config.DELIVERY_FEE_POINTS, "delivery_fee", related_trade_id=trade.id)
    else:
        trade.delivery_fee_points = 0
    update_trade(trade)
    _decline_other_proposals_for(trade)
    _notify(_trade_parties(trade), "Trade accepted", f"Drop off at: {trade.escrow_hub}", trade.id)
    return trade


def _decline_other_proposals_for(accepted: Trade) -> None:
    """A listing can have several pending direct-trade proposals at once
    (the owner picks whichever offer they like) — once one is accepted the
    rest are no longer possible, so auto-decline them and free up whatever
    each of those proposers had put up, instead of leaving them stuck
    PENDING forever with no way to know their offer is moot."""
    if accepted.kind != TradeKind.DIRECT:
        return
    others = [
        t for t in load_trades()
        if t.id != accepted.id and t.kind == TradeKind.DIRECT
        and t.status == TradeStatus.PROPOSED
        and t.requested_listing_id == accepted.requested_listing_id
    ]
    for other in others:
        other.status = TradeStatus.DECLINED
        update_trade(other)
        _release_pending(other)
        _notify([other.proposer_id], "Offer not chosen",
                "The owner accepted a different offer for this item.", other.id)


def bot_auto_deliver(trade: Trade, local_user_id: str) -> Trade:
    """Simulates the other party dropping off their side shortly after
    acceptance — see mark_delivered's docstring for why this exists."""
    other = other_party_id(trade, local_user_id)
    return mark_delivered(trade, other) if other else trade


def other_party_id(trade: Trade, local_user_id: str) -> str:
    """The non-local side of a direct trade — whichever of proposer/owner
    isn't the local user. There's no second real person behind this app,
    so this id is who the UI auto-delivers on behalf of."""
    if trade.proposer_id != local_user_id:
        return trade.proposer_id
    listings = {l.id: l for l in load_listings()}
    requested = listings.get(trade.requested_listing_id)
    return requested.owner_id if requested else ""


def mark_delivered(trade: Trade, user_id: str, proof_photo_path: str = "") -> Trade:
    """Records that `user_id`'s side of a direct trade has dropped off
    their item or finished their service. Once *both* sides are in, the
    trade escalates to IN_ESCROW for verification."""
    if user_id == trade.proposer_id:
        trade.proposer_delivered = True
        trade.proposer_delivered_at = time()
    else:
        trade.owner_delivered = True
        trade.owner_delivered_at = time()
    if proof_photo_path:
        trade.proof_photo_path = proof_photo_path
        trade.proof_submitted = True
    if trade.proposer_delivered and trade.owner_delivered:
        trade.status = TradeStatus.IN_ESCROW
    update_trade(trade)
    return trade


def flag_dispute(trade: Trade, note: str = "") -> Trade:
    trade.dispute_flagged = True
    trade.dispute_note = note
    update_trade(trade)
    _notify(_trade_parties(trade), "Trade disputed",
            note or "A problem was reported with this trade.", trade.id)
    return trade


def verify_trade(trade: Trade, approved: bool) -> Trade:
    parties = _trade_parties(trade)
    trade.proof_verified = approved
    if approved:
        _settle_ownership(trade)
        trade.status = TradeStatus.COMPLETED
        update_trade(trade)
        _notify(parties, "Trade completed", "Ownership has been transferred. Leave a review!", trade.id)
    else:
        trade.status = TradeStatus.RETURNED
        update_trade(trade)
        _release_pending(trade)
        _notify(parties, "Trade returned", "Verification failed — item(s) are being returned to their owners.", trade.id)
    return trade


def assign_hub(trade_id: str) -> str:
    digest = hashlib.sha1(trade_id.encode("utf-8")).hexdigest()
    idx = int(digest[:4], 16) % len(config.ESCROW_HUB_NAMES)
    return config.ESCROW_HUB_NAMES[idx]


# ------------------------------------------------------------------ helpers --

def _mark_pending(*listing_ids: str) -> None:
    listings = {l.id: l for l in load_listings()}
    for lid in listing_ids:
        listing = listings.get(lid)
        if listing and listing.status == ListingStatus.AVAILABLE:
            listing.status = ListingStatus.PENDING
    save_listings(list(listings.values()))


def _release_pending(trade: Trade) -> None:
    """Declined/returned trades free up the listing(s) again."""
    ids = [leg.listing_id for leg in trade.legs] if trade.legs else [trade.offered_listing_id, trade.requested_listing_id]
    listings = {l.id: l for l in load_listings()}
    for lid in ids:
        listing = listings.get(lid)
        if listing and listing.status == ListingStatus.PENDING:
            listing.status = ListingStatus.AVAILABLE
    save_listings(list(listings.values()))


def _settle_ownership(trade: Trade) -> None:
    listings = {l.id: l for l in load_listings()}

    def transfer(listing_id: str, new_owner: str) -> None:
        listing = listings.get(listing_id)
        if listing:
            listing.owner_id = new_owner
            listing.status = ListingStatus.TRADED

    if trade.legs:
        for leg in trade.legs:
            transfer(leg.listing_id, leg.receiver_id)
    else:
        offered = listings.get(trade.offered_listing_id)
        requested = listings.get(trade.requested_listing_id)
        if offered and requested:
            other_owner = requested.owner_id
            transfer(trade.offered_listing_id, other_owner)
            transfer(trade.requested_listing_id, trade.proposer_id)

    save_listings(list(listings.values()))


def _trade_parties(trade: Trade) -> set[str]:
    if trade.legs:
        return {leg.giver_id for leg in trade.legs} | {leg.receiver_id for leg in trade.legs}
    listings = {l.id: l for l in load_listings()}
    parties = {trade.proposer_id}
    requested = listings.get(trade.requested_listing_id)
    if requested:
        parties.add(requested.owner_id)
    return parties


def _notify(user_ids: set[str], title: str, body: str, related_id: str) -> None:
    for uid in user_ids:
        add_notification(Notification(user_id=uid, kind="trade_status", title=title, body=body, related_id=related_id))
