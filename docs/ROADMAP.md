# Roadmap / Next Steps

## Deliberately out of scope right now
- [ ] Real payment processing for Buy Points — the store pages and mock
      credit exist; no payment processor is wired up anywhere.
- [ ] Android packaging (buildozer/APK) — this is a desktop-first Python app
      by design; the UI is responsive but no Android build has been attempted.
- [ ] A real multi-user backend/networking layer — every "other trader" is
      simulated locally; `core/storage.py` is the seam to swap in a real API.

## Natural next steps
- [ ] Real escrow verification UI for a human "ops" role, instead of the
      single-player "simulate hub verification" approve/reject buttons.
- [ ] Per-leg delivery method/fee for multi-party loops (currently the whole
      loop shares one delivery choice).
- [ ] Reviews: a "leave a review" prompt after a trade completes (the data
      model and `core/storage.reviews_for_user` already support it).
- [ ] Recently-viewed rail on Home (view_count is already tracked per listing).
- [ ] Live re-theming from the Settings accent-color/text-size pickers —
      currently stored as preferences but not yet applied at runtime.
