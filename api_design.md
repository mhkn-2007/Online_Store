/auth

    post /register

 post /verify-email

    post /login

    post /logout

    post /refresh

    patch /password


/vendors

    get 

    get /me

    get /{v_id}

    get /{v_id}/products

    get /{v_id}/orders

    get /{v_id}/orders/statistics

    post

    post /{v_id}/products

    delete /{v_id}   
    
    delete /{v_id}/products/{p_id}

    patch /{v_id}                
                                                             
    patch /{v_id}/products/{p_id}

    patch /{v_id}/orders/{o_id}


/cart

    get

    post /items

    patch /items/{item_id}

    delete /items

    delete /items/{item_id}


/wallet

    get 

    get /transactions

    get /transactions/{transaction_id}

    post /deposit


/orders

    post /{order_id}/payment

    post    

    post /{order_id}/cancellation

    get /me

    get /me/{o_id}


/products

    get

    get /{p_id}


/users

    get /me

    patch /me


/admin

    get /users

    get /users/{u_id}

    patch /users/{u_id}

    delete /users/{u_id}

    get /vendors

    get /vendors/{v_id}

    patch /vendors/{v_id}

    delete /vendors/{v_id}

    get /products

    get /products/{p_id}

    patch /products/{p_id}

    delete /products/{p_id}

    get /orders 

    get /orders/{o_id}

    patch /orders/{o_id}

    get /statistics


## User management notes

- `/users/me` returns the authenticated user's profile and directly edits only username and phone. Email changes use the verification endpoints below.
- `POST /users/me/email-change` sends a one-time code to the proposed new address; the current email remains unchanged until `POST /users/me/email-change/verify` confirms it. Email addresses already used by another account are rejected (409). Admin profile edits cannot bypass this verification flow.
- `/admin/users` requires the `admin` role (403 otherwise). `GET` accepts `page`, `page_size` (max 100) and `is_active`; deactivated users are listed by default.
- `DELETE /admin/users/{u_id}` sets `is_active=false` (records are kept). The user can no longer log in, refresh, reset the password or use existing tokens. Admins cannot deactivate themselves (409). There is no reactivation endpoint yet.
- Email changes are handled by the user-management email-change request and confirmation endpoints. The current address stays in place until the new address is verified.
- There is no API to grant the admin role. Run once in the database: `UPDATE users SET role = 'admin' WHERE email = '...';`
