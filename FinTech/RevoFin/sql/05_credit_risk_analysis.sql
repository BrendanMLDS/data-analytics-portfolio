-- One row per loan per dimension. Never add totals across dimensions.
-- Combine thin grades for display and omit groups under 30 from shared exports.
CREATE TEMP VIEW labeled AS
SELECT *,CASE WHEN grade IN ('A','B','C') THEN grade ELSE 'D-G' END risk_band,
 CASE WHEN rate<.08 THEN '01 Under 8%' WHEN rate<.10 THEN '02 8 to <10%'
 WHEN rate<.15 THEN '03 10 to <15%' ELSE '04 15%+' END rate_band
FROM book;
CREATE TEMP VIEW segments AS
SELECT dimension,label,count(*) loans,sum(funded) funded,round(avg(funded),2) mean_amount,
 percentile_cont(.5) WITHIN GROUP(ORDER BY funded) median_amount,
 round(100*avg(rate),3) rate_pct,sum(adverse) events,round(100*avg(adverse),3) adverse_pct,
 sum(late) late,round(100*avg(late),3) late_pct,sum(closed) closed,
 round(100.0*sum(charged)/nullif(sum(closed),0),3) closed_charge_pct,
 sum(funded*adverse) adverse_original
FROM labeled CROSS JOIN LATERAL (VALUES
 ('grade',risk_band),('purpose',purpose),('term',term),('rate',rate_band),
 ('region',region),('state',state),('type',kind),('link',matched::text),
 ('home',home_ownership),('tenure',CASE WHEN matched THEN coalesce(emp_length,'Unknown') END),
 ('income',CASE WHEN annual_inc<50000 THEN '01 Under 50k' WHEN annual_inc<75000 THEN '02 50 to <75k'
 WHEN annual_inc<100000 THEN '03 75 to <100k' WHEN annual_inc>=100000 THEN '04 100k+' END),
 ('size',CASE WHEN funded<10000 THEN '01 Under 10k' WHEN funded<20000 THEN '02 10 to <20k'
 WHEN funded<30000 THEN '03 20 to <30k' ELSE '04 30k+' END)
) AS groups(dimension,label)
WHERE label IS NOT NULL GROUP BY 1,2 HAVING count(*)>=30 ORDER BY 1,2;
\copy (SELECT * FROM segments) TO 'outputs/reports/segments.csv' CSV HEADER
