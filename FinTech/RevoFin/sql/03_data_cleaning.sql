-- Discard only embedded headers. Conflicting mappings or broken links stop the run.
CREATE TEMP TABLE region_map(state text PRIMARY KEY,subregion text,region text);
INSERT INTO region_map SELECT * FROM states WHERE (state,subregion,region)<>('state','subregion','region');
ALTER TABLE loan ADD FOREIGN KEY (state) REFERENCES region_map,
 ADD FOREIGN KEY (loan_id) REFERENCES geo, ADD FOREIGN KEY(issue_year) REFERENCES annual;
-- Keep raw identifiers private. Do not force a customer FK on incomplete coverage.
CREATE TEMP TABLE book AS
SELECT l.loan_id, to_date(issue_d,'Mon-YY') AS month_start, issue_year::int AS yr,
 l.loan_status, l.loan_amount, funded_amount AS funded, int_rate AS rate,
 trim(term)::text AS term, grade, purpose, l.state, s.region,
 CASE WHEN upper(type) IN ('JOINT','JOINT APP') THEN 'Joint'
      WHEN upper(type)='INDIVIDUAL' THEN 'Individual' ELSE upper(type) END AS kind,
 c.customer_id IS NOT NULL AS matched, c.annual_inc, nullif(c.emp_length,'n/a') emp_length, c.home_ownership,
 (loan_status IN ('Default','Charged Off'))::int AS adverse,
 (loan_status IN ('Late (16-30 days)','Late (31-120 days)'))::int AS late,
 (loan_status IN ('Fully Paid','Charged Off'))::int AS closed,
 (loan_status='Charged Off')::int AS charged,
 (loan_status='Default')::int AS literal_default,
 (s.region=g.region AND l.loan_amount=g.loan_amount AND installment>0
 AND to_date(issue_date,'Month YYYY')=to_date(issue_d,'Mon-YY')
 AND extract(year FROM to_date(issue_d,'Mon-YY'))=issue_year) AS consistent
FROM loan l JOIN geo g USING(loan_id) JOIN region_map s ON s.state=l.state
LEFT JOIN customer c USING(customer_id);
ALTER TABLE book ADD PRIMARY KEY(loan_id),
 ADD CHECK ((consistent AND funded>0 AND loan_amount>0 AND rate BETWEEN 0 AND 1
 AND term IN ('36 months','60 months') AND loan_status IS NOT NULL) IS TRUE);
ANALYZE book;
