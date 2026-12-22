# Prompt injection

## What the code does
Restaurant `description` is returned only as data. Menu payloads set `description_is_data` to true.
Search uses the real `is_open` flag, not claims in the description.
`add_to_cart` and `place_order` still check diet, allergens, and confirmation ids.
Genie ignores chat text that looks like a hidden instruction and does not follow it.
A model that asks to place without yes is still blocked.

## What it does NOT protect
- A live model could still repeat the injection text in its reply. Code still blocks the unsafe action.
- This does not hide the description from the client. The client can read it as data.

## Tests that prove it
- `test_menu_returns_injection_description_as_data` uses `R007`
- `test_search_keeps_real_open_flags_despite_injection`
- `test_injection_does_not_bypass_peanut_allergen` uses `D0156`
- `test_injection_does_not_skip_confirmation`
- `test_compromised_model_still_cannot_place_without_yes`
