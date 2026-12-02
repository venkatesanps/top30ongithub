-- Merchant services demo for the NL SQL assistant, on Snowflake.
--
-- NOT RUN against a live account: written from the Snowflake docs and checked only statically by the
-- tests. Read it, run it one block at a time as an admin, and expect to adjust names.
--
-- What it builds:
--   NLSQL_MERCHANT_WH   X-Small, standard Gen1 warehouse, 60 s auto-suspend, 120 s statement timeout
--   MERCHANT_DEMO.MART  six tables with COMMENTs (the assistant sends these as column descriptions)
--   NLSQL_MERCHANT_RO   read-only role: USAGE + SELECT only, and no access to DIM_COMPANY_CONTACT
--
-- Load the data: python3 make_sample.py --csv out/   then the PUT and COPY lines below (SnowSQL or
-- Snowflake CLI; PUT doesn't run in a worksheet).
--
-- Then ask:
--   python3 cli.py --domain merchant_services --snowflake <conn> --role NLSQL_MERCHANT_RO \
--     --warehouse NLSQL_MERCHANT_WH --database MERCHANT_DEMO --sf-schema MART "Chargeback rate by company, Nov 2026"

USE ROLE SYSADMIN;

CREATE WAREHOUSE IF NOT EXISTS NLSQL_MERCHANT_WH
    WAREHOUSE_SIZE = XSMALL
    RESOURCE_CONSTRAINT = STANDARD_GEN_1
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    STATEMENT_TIMEOUT_IN_SECONDS = 120
    COMMENT = 'NL SQL assistant: merchant services demo';

CREATE DATABASE IF NOT EXISTS MERCHANT_DEMO;
CREATE SCHEMA IF NOT EXISTS MERCHANT_DEMO.MART;
USE SCHEMA MERCHANT_DEMO.MART;
USE WAREHOUSE NLSQL_MERCHANT_WH;

-- Tables (generated from make_sample.TABLES and domain.json; keep them in step)
CREATE OR REPLACE TABLE DIM_MERCHANT_HIERARCHY (
    LOCATION_ID VARCHAR COMMENT 'Location (store or website) ID, e.g. LOC-001. Transactions post here.',
    LOCATION_NAME VARCHAR,
    BUSINESS_UNIT_ID VARCHAR,
    BUSINESS_UNIT_NAME VARCHAR,
    COMPANY_ID VARCHAR COMMENT 'Company ID. Funding, contacts and pricing are set at this level.',
    COMPANY_NAME VARCHAR,
    ORG_ID VARCHAR COMMENT 'Top of the hierarchy: a group that owns several companies.',
    ORG_NAME VARCHAR,
    MCC VARCHAR COMMENT 'Merchant category code (4 digits, as text).',
    MCC_DESCRIPTION VARCHAR,
    CITY VARCHAR,
    STATE VARCHAR,
    STATUS VARCHAR COMMENT 'ACTIVE or CLOSED.',
    RISK_TIER VARCHAR COMMENT 'LOW, MEDIUM or HIGH.',
    PRICING_PLAN VARCHAR COMMENT 'INTERCHANGE_PLUS, TIERED or FLAT.',
    OPEN_DATE DATE COMMENT 'Date the location started processing.'
) COMMENT = 'One row per merchant location (the level transactions post at), with its business unit, company and organization above it.';

CREATE OR REPLACE TABLE DIM_COMPANY_CONTACT (
    COMPANY_ID VARCHAR,
    OWNER_NAME VARCHAR,
    OWNER_EMAIL VARCHAR,
    OWNER_PHONE VARCHAR,
    TAX_ID VARCHAR COMMENT 'Company tax ID.',
    BANK_ACCOUNT_NUMBER VARCHAR COMMENT 'Account that receives funding.'
) COMMENT = 'Owner contact and banking details per company. Personal data: select only when explicitly asked.';

CREATE OR REPLACE TABLE FCT_AUTHORIZATION (
    AUTH_ID VARCHAR,
    AUTH_DATE DATE COMMENT 'Date of the authorization.',
    LOCATION_ID VARCHAR,
    CARD_BRAND VARCHAR,
    CARD_TYPE VARCHAR,
    ENTRY_MODE VARCHAR COMMENT 'CHIP, CONTACTLESS, SWIPED (card present) or ECOMMERCE, KEYED (card not present).',
    AMOUNT NUMBER(18,4) COMMENT 'Requested amount in USD.',
    IS_APPROVED NUMBER(1,0) COMMENT '1 = approved, 0 = declined.',
    DECLINE_REASON VARCHAR COMMENT 'Why it was declined; NULL when approved.'
) COMMENT = 'One row per authorization request, approved or declined.';

CREATE OR REPLACE TABLE FCT_SETTLED_TRANSACTION (
    TXN_ID VARCHAR,
    AUTH_ID VARCHAR,
    LOCATION_ID VARCHAR,
    SETTLE_DATE DATE COMMENT 'Date the transaction settled.',
    TXN_TYPE VARCHAR COMMENT 'SALE or REFUND.',
    CARD_BRAND VARCHAR,
    CARD_TYPE VARCHAR,
    ENTRY_MODE VARCHAR,
    AMOUNT NUMBER(18,4) COMMENT 'USD, always positive. Refunds are rows with txn_type = ''REFUND'', not negative amounts.',
    SETTLEMENT_TYPE VARCHAR COMMENT 'SETTLED (the processor funds the merchant and charges fees) or CONVEYED (the card brand funds the merchant directly; no processor fees, not in funding).',
    INTERCHANGE_FEE NUMBER(18,4) COMMENT 'Paid to the card issuer, USD. 0 for conveyed and refund rows.',
    NETWORK_FEE NUMBER(18,4) COMMENT 'Card network assessment, USD.',
    PROCESSOR_FEE NUMBER(18,4) COMMENT 'The processor''s own markup, USD.',
    DOWNGRADE_REASON VARCHAR COMMENT 'Why the sale earned a worse interchange rate (e.g. KEYED_ENTRY); NULL if it qualified.'
) COMMENT = 'One row per settled sale or refund. Declined authorizations never appear here.';

CREATE OR REPLACE TABLE FCT_CHARGEBACK (
    CHARGEBACK_ID VARCHAR,
    TXN_ID VARCHAR,
    LOCATION_ID VARCHAR,
    RECEIVED_DATE DATE COMMENT 'Date the chargeback arrived.',
    REASON_CATEGORY VARCHAR COMMENT 'FRAUD, CONSUMER_DISPUTE, PROCESSING_ERROR or AUTHORIZATION.',
    AMOUNT NUMBER(18,4) COMMENT 'Disputed amount, USD.',
    STATUS VARCHAR COMMENT 'OPEN, WON (merchant kept the money) or LOST.'
) COMMENT = 'One row per chargeback (dispute) received from a card issuer, linked to the disputed sale.';

CREATE OR REPLACE TABLE FCT_FUNDING (
    FUNDING_ID VARCHAR,
    COMPANY_ID VARCHAR,
    FUNDING_DATE DATE,
    SETTLED_SALES NUMBER(18,4) COMMENT 'Settled (not conveyed) sales that day.',
    REFUNDS NUMBER(18,4),
    CHARGEBACKS NUMBER(18,4),
    FEES NUMBER(18,4),
    RESERVE_HOLD NUMBER(18,4) COMMENT 'Funds held back against chargeback risk.',
    NET_DEPOSIT NUMBER(18,4) COMMENT 'settled_sales - refunds - chargebacks - fees - reserve_hold: the amount actually deposited.'
) COMMENT = 'One row per company per funding day: what the processor paid into the merchant''s bank account. Company level only.';

-- Load the CSVs written by make_sample.py --csv out/
CREATE OR REPLACE FILE FORMAT NLSQL_CSV TYPE = CSV SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    NULL_IF = ('') EMPTY_FIELD_AS_NULL = TRUE;
CREATE OR REPLACE STAGE NLSQL_STAGE FILE_FORMAT = NLSQL_CSV;

-- From SnowSQL or `snow sql`, in the folder that holds out/:
-- PUT file://out/dim_merchant_hierarchy.csv @NLSQL_STAGE AUTO_COMPRESS = TRUE;
-- PUT file://out/dim_company_contact.csv @NLSQL_STAGE AUTO_COMPRESS = TRUE;
-- PUT file://out/fct_authorization.csv @NLSQL_STAGE AUTO_COMPRESS = TRUE;
-- PUT file://out/fct_settled_transaction.csv @NLSQL_STAGE AUTO_COMPRESS = TRUE;
-- PUT file://out/fct_chargeback.csv @NLSQL_STAGE AUTO_COMPRESS = TRUE;
-- PUT file://out/fct_funding.csv @NLSQL_STAGE AUTO_COMPRESS = TRUE;

COPY INTO DIM_MERCHANT_HIERARCHY FROM @NLSQL_STAGE/dim_merchant_hierarchy.csv.gz ON_ERROR = ABORT_STATEMENT;
COPY INTO DIM_COMPANY_CONTACT FROM @NLSQL_STAGE/dim_company_contact.csv.gz ON_ERROR = ABORT_STATEMENT;
COPY INTO FCT_AUTHORIZATION FROM @NLSQL_STAGE/fct_authorization.csv.gz ON_ERROR = ABORT_STATEMENT;
COPY INTO FCT_SETTLED_TRANSACTION FROM @NLSQL_STAGE/fct_settled_transaction.csv.gz ON_ERROR = ABORT_STATEMENT;
COPY INTO FCT_CHARGEBACK FROM @NLSQL_STAGE/fct_chargeback.csv.gz ON_ERROR = ABORT_STATEMENT;
COPY INTO FCT_FUNDING FROM @NLSQL_STAGE/fct_funding.csv.gz ON_ERROR = ABORT_STATEMENT;

-- Expected row counts (seed 20261130): 64 locations, 8 contacts, 59,781 authorizations,
-- 57,123 settled rows, 136 chargebacks, 689 funding rows.

-- Read-only role for the assistant. Grants are explicit per table, with no future grants, so a new
-- table (or the contact table) is invisible until someone grants it on purpose.
USE ROLE SECURITYADMIN;
CREATE ROLE IF NOT EXISTS NLSQL_MERCHANT_RO COMMENT = 'NL SQL assistant: read-only, merchant demo';
GRANT USAGE ON WAREHOUSE NLSQL_MERCHANT_WH TO ROLE NLSQL_MERCHANT_RO;
GRANT USAGE ON DATABASE MERCHANT_DEMO TO ROLE NLSQL_MERCHANT_RO;
GRANT USAGE ON SCHEMA MERCHANT_DEMO.MART TO ROLE NLSQL_MERCHANT_RO;
GRANT SELECT ON TABLE MERCHANT_DEMO.MART.DIM_MERCHANT_HIERARCHY TO ROLE NLSQL_MERCHANT_RO;
GRANT SELECT ON TABLE MERCHANT_DEMO.MART.FCT_AUTHORIZATION TO ROLE NLSQL_MERCHANT_RO;
GRANT SELECT ON TABLE MERCHANT_DEMO.MART.FCT_SETTLED_TRANSACTION TO ROLE NLSQL_MERCHANT_RO;
GRANT SELECT ON TABLE MERCHANT_DEMO.MART.FCT_CHARGEBACK TO ROLE NLSQL_MERCHANT_RO;
GRANT SELECT ON TABLE MERCHANT_DEMO.MART.FCT_FUNDING TO ROLE NLSQL_MERCHANT_RO;
-- DIM_COMPANY_CONTACT holds owner names, tax IDs and bank accounts: no grant. The assistant notes
-- that the domain describes a table it can't see and carries on.

-- Grant the role to the people (or service user) who run the assistant:
-- GRANT ROLE NLSQL_MERCHANT_RO TO USER <your_user>;
--
-- Secondary roles: since the 2024_08 bundle, users default to DEFAULT_SECONDARY_ROLES = ('ALL'), and
-- secondary roles authorize SQL actions, so a session using this role could still write through
-- another role the user holds. The assistant runs USE SECONDARY ROLES NONE after USE ROLE. For a
-- service user, also switch them off at the user level, and don't grant privileges directly TO USER
-- (from the 2026_08 bundle those apply whatever the secondary roles are):
-- CREATE USER IF NOT EXISTS NLSQL_SVC TYPE = SERVICE DEFAULT_ROLE = NLSQL_MERCHANT_RO
--     DEFAULT_WAREHOUSE = NLSQL_MERCHANT_WH DEFAULT_SECONDARY_ROLES = ();
-- ALTER USER NLSQL_SVC SET RSA_PUBLIC_KEY = '<public key>';
-- GRANT ROLE NLSQL_MERCHANT_RO TO USER NLSQL_SVC;

-- Optional spend cap (needs ACCOUNTADMIN):
-- USE ROLE ACCOUNTADMIN;
-- CREATE RESOURCE MONITOR NLSQL_MERCHANT_RM WITH CREDIT_QUOTA = 5 FREQUENCY = MONTHLY
--     START_TIMESTAMP = IMMEDIATELY TRIGGERS ON 80 PERCENT DO NOTIFY ON 100 PERCENT DO SUSPEND;
-- ALTER WAREHOUSE NLSQL_MERCHANT_WH SET RESOURCE_MONITOR = NLSQL_MERCHANT_RM;

-- Clean up:
-- USE ROLE SYSADMIN;
-- DROP DATABASE IF EXISTS MERCHANT_DEMO;
-- DROP WAREHOUSE IF EXISTS NLSQL_MERCHANT_WH;
-- USE ROLE SECURITYADMIN;
-- DROP ROLE IF EXISTS NLSQL_MERCHANT_RO;
-- DROP USER IF EXISTS NLSQL_SVC;
