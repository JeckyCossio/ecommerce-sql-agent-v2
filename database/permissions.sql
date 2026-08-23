REVOKE CREATE ON SCHEMA public FROM PUBLIC;

GRANT CONNECT ON DATABASE ecommerce_logistica TO ecommerce_reader;
GRANT USAGE ON SCHEMA public TO ecommerce_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO ecommerce_reader;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO ecommerce_reader;

ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_admin IN SCHEMA public
    GRANT SELECT ON TABLES TO ecommerce_reader;

ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_admin IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO ecommerce_reader;

