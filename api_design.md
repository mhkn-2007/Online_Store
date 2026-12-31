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