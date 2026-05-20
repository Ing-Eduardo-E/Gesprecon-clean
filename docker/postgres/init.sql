-- Inicialización de bases de datos para el monorepo Gesprecon (dev).
-- Una instancia Postgres con una DB por servicio.
-- En producción cada servicio puede apuntar a su propia instancia.

CREATE DATABASE core_platform_db
    WITH ENCODING 'UTF8'
         LC_COLLATE 'en_US.utf8'
         LC_CTYPE   'en_US.utf8'
         TEMPLATE template0;

CREATE DATABASE iam_db
    WITH ENCODING 'UTF8'
         LC_COLLATE 'en_US.utf8'
         LC_CTYPE   'en_US.utf8'
         TEMPLATE template0;

-- Extensión uuid-ossp (UUIDv4 server-side, opcional — Python lo genera igual).
\c core_platform_db
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

\c iam_db
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
