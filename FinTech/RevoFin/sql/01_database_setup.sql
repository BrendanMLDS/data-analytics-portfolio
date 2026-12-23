-- Use a fresh, private project database. Session tables disappear on disconnect.
CREATE TEMP TABLE loan(loan_id bigint PRIMARY KEY, customer_id text UNIQUE NOT NULL,
 loan_status text, loan_amount numeric, state text, funded_amount numeric,
 term text, int_rate numeric, installment numeric, grade text, issue_d text,
 issue_date text, issue_year numeric, pymnt_plan boolean, type text,
 purpose text, description text, notes text);
CREATE TEMP TABLE customer(customer_id text PRIMARY KEY, emp_title text, emp_length text,
 home_ownership text, annual_inc numeric, annual_inc_joint numeric,
 verification_status text, zip_code text, addr_state text, avg_cur_bal numeric, tot_cur_bal numeric);
CREATE TEMP TABLE geo(loan_id bigint PRIMARY KEY, loan_amount numeric, region text);
CREATE TEMP TABLE states(state text, subregion text, region text);
CREATE TEMP TABLE annual(issue_year numeric PRIMARY KEY, loan_count int);
CREATE TEMP TABLE purpose_file(issue_year numeric PRIMARY KEY, loan_count int);
\copy loan FROM 'data/raw/loan_finance_revou.csv' CSV HEADER
\copy customer FROM 'data/raw/customer_finance_revou.csv' CSV HEADER
\copy geo FROM 'data/raw/loan_with_region_finance_revou.csv' CSV HEADER
\copy states FROM 'data/raw/state_regions_finance_revou.csv' CSV HEADER
\copy annual FROM 'data/raw/loan_count_by_year_finance_revou.csv' CSV HEADER
\copy purpose_file FROM 'data/raw/loan_purposes_finance_revou.csv' CSV HEADER
