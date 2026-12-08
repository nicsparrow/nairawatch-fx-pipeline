-- Q1 Weekly movement over the last 60 days
WITH weekly AS (
 SELECT currency_code, DATE_TRUNC('week',rate_date)::date AS week_start, AVG(ngn_rate) AS avg_rate
 FROM daily_rates WHERE rate_date>=CURRENT_DATE-INTERVAL '60 days' AND is_valid GROUP BY 1,2)
SELECT *, ROUND(100*(avg_rate-LAG(avg_rate) OVER(PARTITION BY currency_code ORDER BY week_start))/NULLIF(LAG(avg_rate) OVER(PARTITION BY currency_code ORDER BY week_start),0),2) AS wow_change_pct
FROM weekly ORDER BY currency_code,week_start;

-- Q2 Best and worst day to buy each currency
WITH r AS (SELECT *, RANK() OVER(PARTITION BY currency_code ORDER BY ngn_rate) AS best_rank,RANK() OVER(PARTITION BY currency_code ORDER BY ngn_rate DESC) AS worst_rank FROM daily_rates WHERE rate_date>=CURRENT_DATE-INTERVAL '60 days' AND is_valid)
SELECT currency_code,MAX(rate_date) FILTER(WHERE best_rank=1) AS best_date,MIN(ngn_rate) AS best_rate,MAX(rate_date) FILTER(WHERE worst_rank=1) AS worst_date,MAX(ngn_rate) AS worst_rate FROM r GROUP BY currency_code ORDER BY currency_code;

-- Q3 Seven-day moving average and today's position
WITH m AS (SELECT *,AVG(ngn_rate) OVER(PARTITION BY currency_code ORDER BY rate_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS ma_7 FROM daily_rates)
SELECT rate_date,currency_code,ngn_rate,ROUND(ma_7,6) AS moving_avg_7,CASE WHEN ngn_rate>ma_7 THEN 'ABOVE' WHEN ngn_rate<ma_7 THEN 'BELOW' ELSE 'EQUAL' END AS position FROM m WHERE rate_date=(SELECT MAX(rate_date) FROM daily_rates) ORDER BY currency_code;

-- Q4 Daily moves larger than 2 percent
WITH d AS (SELECT *,100*(ngn_rate-LAG(ngn_rate) OVER(PARTITION BY currency_code ORDER BY rate_date))/NULLIF(LAG(ngn_rate) OVER(PARTITION BY currency_code ORDER BY rate_date),0) AS move_pct FROM daily_rates WHERE rate_date>=CURRENT_DATE-INTERVAL '61 days' AND is_valid)
SELECT rate_date,currency_code,ngn_rate,ROUND(move_pct,2) AS move_pct FROM d WHERE ABS(move_pct)>2 ORDER BY rate_date,currency_code;

-- Q5 Most volatile currency, measured by standard deviation of daily percentage returns
WITH d AS (SELECT *,100*(ngn_rate-LAG(ngn_rate) OVER(PARTITION BY currency_code ORDER BY rate_date))/NULLIF(LAG(ngn_rate) OVER(PARTITION BY currency_code ORDER BY rate_date),0) AS return_pct FROM daily_rates WHERE rate_date>=CURRENT_DATE-INTERVAL '61 days' AND is_valid), v AS (SELECT currency_code,STDDEV_SAMP(return_pct) AS volatility FROM d GROUP BY currency_code)
SELECT currency_code,ROUND(volatility,4) AS volatility_pct FROM v ORDER BY volatility DESC NULLS LAST;
