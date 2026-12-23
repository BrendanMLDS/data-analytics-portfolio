-- Rank both frequency and event burden so a small high-rate group cannot dominate planning.
CREATE TEMP VIEW priorities AS
SELECT dimension,label,loans,events,adverse_pct,
 rank() OVER(PARTITION BY dimension ORDER BY events DESC) burden_rank,
 dense_rank() OVER(PARTITION BY dimension ORDER BY adverse_pct DESC) frequency_rank
FROM segments WHERE loans>=200 ORDER BY 1,6;
\copy (SELECT * FROM priorities) TO 'outputs/reports/priorities.csv' CSV HEADER
-- Compare grades within issue years. Preserve denominators for uncertainty checks.
CREATE TEMP VIEW cells AS
SELECT yr,risk_band,count(*) loans,sum(adverse) events,100*avg(adverse) adverse_pct,
 100*avg(rate) rate_pct,avg(funded) mean_amount
FROM labeled GROUP BY 1,2 HAVING count(*)>=30 ORDER BY 1,2;
\copy (SELECT * FROM cells) TO 'outputs/reports/cells.csv' CSV HEADER
-- Compare A and B using the same distribution of year, term and purpose.
-- Restrict both to strata with at least 30 of each grade. Pooled counts are weights.
CREATE TEMP VIEW adjusted AS
WITH strata AS (
 SELECT yr,term,purpose,count(*) n,count(*) FILTER(WHERE grade='A') na,
 count(*) FILTER(WHERE grade='B') nb,
 avg(adverse) FILTER(WHERE grade='A') a,avg(adverse) FILTER(WHERE grade='B') b
 FROM book WHERE grade IN ('A','B') GROUP BY 1,2,3)
SELECT count(*) strata,sum(na) grade_a,sum(nb) grade_b,
 100*sum(a*n)/sum(n) a_pct,100*sum(b*n)/sum(n) b_pct,
 100*sum((b-a)*n)/sum(n) gap_pp FROM strata WHERE least(na,nb)>=30;
\copy (SELECT * FROM adjusted) TO 'outputs/reports/adjusted.csv' CSV HEADER
-- Does the purpose comparison hold in the grades common to both products?
CREATE TEMP VIEW mix AS
SELECT purpose,coalesce(grade,'A+B') band,count(*) loans,sum(adverse) events,
 100*avg(adverse) adverse_pct,100*avg(closed) closed_pct
FROM book WHERE grade IN ('A','B')
GROUP BY GROUPING SETS ((purpose,grade),(purpose)) ORDER BY 1,2;
\copy (SELECT * FROM mix) TO 'outputs/reports/mix.csv' CSV HEADER
