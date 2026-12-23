-- SQLite. Keep registration cohorts distinct from contract signing periods.
CREATE UNIQUE INDEX first_renewal ON contract(leads_id,reten_flag);
CREATE UNIQUE INDEX agreement ON contract(contract_id);
CREATE UNIQUE INDEX offer ON discounts(contract_id);
CREATE UNIQUE INDEX discount_key ON discount_type(discount_type_code);
CREATE UNIQUE INDEX lead ON leads(leads_id);
CREATE UNIQUE INDEX steps ON funnel_new(leads_id,stage_id);
CREATE UNIQUE INDEX page ON google_analytics(ga_id);

CREATE VIEW deals AS
SELECT c.*,substr(c.date,1,4) yr,
 substr(c.date,6,2) IN ('01','04','07','10') campaign,
 c.number_of_employee*c.user_price gross,
 coalesce(d.user_price_after,c.user_price)*c.number_of_employee net,
 d.discount_type_code,t.discount_type
FROM contract c LEFT JOIN discounts d USING(contract_id)
LEFT JOIN discount_type t USING(discount_type_code);

CREATE VIEW funnel AS
WITH progress AS (
 SELECT stage_id,stage,count(*) reached FROM funnel_new JOIN stage USING(stage_id)
 GROUP BY stage_id,stage
)
SELECT *,lead(reached) OVER (ORDER BY stage_id)*1.0/reached progression FROM progress ORDER BY stage_id;

CREATE VIEW prospects AS
WITH web AS (SELECT leads_id,count(*) pages FROM google_analytics GROUP BY leads_id),
path AS (SELECT leads_id,max(stage_id) last_stage FROM funnel_new GROUP BY leads_id)
SELECT l.leads_id,substr(leads_registered,1,4) registered_year,
 substr(leads_registered,6,2) IN ('01','04','07','10') campaign,
 industry,session_source,coalesce(pages,0) pages,last_stage,
 d.contract_id IS NOT NULL won,coalesce(d.net,0) new_gmv,
 julianday(d.date)-julianday(substr(leads_registered,1,10)) days_to_win
FROM leads l JOIN industries USING(industry_code) JOIN sessions_source USING(session_source_code)
LEFT JOIN web USING(leads_id) LEFT JOIN path USING(leads_id)
LEFT JOIN deals d ON l.leads_id=d.leads_id AND d.reten_flag=0;

CREATE VIEW annual AS
SELECT yr,count(*) contracts,sum(reten_flag=0) new_deals,sum(reten_flag) renewals,
 sum(net) gmv,sum(net*reten_flag) renewal_gmv,sum(gross-net) discount_value,
 sum(net)*1.0/sum(number_of_employee) weighted_seat_price
FROM deals WHERE yr<='2022' GROUP BY yr ORDER BY yr;

CREATE VIEW renewal_moves AS
SELECT r.yr,d.subscription_type original,r.subscription_type renewed,
 count(*) agreements,sum(d.net) original_gmv,sum(r.net) renewal_gmv
FROM deals d JOIN deals r USING(leads_id)
WHERE d.reten_flag=0 AND r.reten_flag=1
GROUP BY r.yr,d.subscription_type,r.subscription_type;
