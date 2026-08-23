BEGIN;

CREATE TABLE categories (
    category_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(100) NOT NULL UNIQUE
);

CREATE TABLE customers (
    customer_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(150) NOT NULL,
    email varchar(255) NOT NULL UNIQUE,
    city varchar(100) NOT NULL,
    state char(2) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT customers_state_format CHECK (state ~ '^[A-Z]{2}$')
);

CREATE TABLE products (
    product_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_id integer NOT NULL REFERENCES categories(category_id),
    name varchar(150) NOT NULL UNIQUE,
    price numeric(12, 2) NOT NULL,
    stock_quantity integer NOT NULL DEFAULT 0,
    active boolean NOT NULL DEFAULT true,
    CONSTRAINT products_positive_price CHECK (price > 0),
    CONSTRAINT products_non_negative_stock CHECK (stock_quantity >= 0)
);

CREATE TABLE orders (
    order_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers(customer_id),
    order_date timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status varchar(20) NOT NULL,
    total_amount numeric(12, 2) NOT NULL,
    CONSTRAINT orders_valid_status CHECK (
        status IN ('pending', 'paid', 'shipped', 'delivered', 'cancelled')
    ),
    CONSTRAINT orders_non_negative_total CHECK (total_amount >= 0)
);

CREATE TABLE order_items (
    order_item_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id integer NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    product_id integer NOT NULL REFERENCES products(product_id),
    quantity integer NOT NULL,
    unit_price numeric(12, 2) NOT NULL,
    CONSTRAINT order_items_positive_quantity CHECK (quantity > 0),
    CONSTRAINT order_items_positive_price CHECK (unit_price > 0),
    CONSTRAINT order_items_unique_product UNIQUE (order_id, product_id)
);

CREATE TABLE payments (
    payment_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id integer NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    payment_method varchar(20) NOT NULL,
    payment_status varchar(20) NOT NULL,
    paid_at timestamptz,
    CONSTRAINT payments_valid_method CHECK (
        payment_method IN ('credit_card', 'debit_card', 'pix', 'boleto')
    ),
    CONSTRAINT payments_valid_status CHECK (
        payment_status IN ('pending', 'approved', 'failed', 'refunded')
    ),
    CONSTRAINT payments_paid_date CHECK (
        (payment_status IN ('approved', 'refunded') AND paid_at IS NOT NULL)
        OR (payment_status IN ('pending', 'failed') AND paid_at IS NULL)
    )
);

CREATE TABLE shipments (
    shipment_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id integer NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    carrier_name varchar(100) NOT NULL,
    estimated_delivery_date date NOT NULL,
    delivered_at timestamptz
);

CREATE TABLE returns (
    return_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id integer NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    reason varchar(255) NOT NULL,
    return_date date NOT NULL,
    status varchar(20) NOT NULL,
    CONSTRAINT returns_valid_status CHECK (
        status IN ('requested', 'approved', 'received', 'rejected')
    )
);

COMMIT;

