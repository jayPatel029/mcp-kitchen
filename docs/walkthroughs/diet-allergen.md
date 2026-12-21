# Diet and allergen checks

## What the code does
`POST /api/cart/add` loads the user from the bearer token and the dish by id.
Code rejects the add when the dish breaks the user's diet or contains a user allergen.
The model is not asked to decide this.

Diet mapping:
- veg: `veg_type` veg only
- jain: veg and `jain_friendly`
- eggetarian: veg or egg
- nonveg: any dish
Allergens always block.

## What it does NOT protect
- `place_order` is not built yet. The same checks must run again there.
- Restaurant description text is stored as data. Injection handling is M5.

## Test that proves it
- `test_add_to_cart_rejects_allergen_dish` uses `D0003` and allergen `tree_nut`
- `test_add_to_cart_rejects_nonveg_for_veg_user` uses `D0002`
- `test_add_to_cart_rejects_non_jain_veg_for_jain_user` uses `D0001`
