DROP TABLE IF EXISTS daily_stock_summary;

CREATE TABLE daily_stock_summary AS
WITH daily AS (
    SELECT
        company,
        date::date                                        AS trade_date,
        (ARRAY_AGG(open_price  ORDER BY date ASC))[1]     AS open_price,
        MAX(high_price)                                   AS high_price,
        MIN(low_price)                                    AS low_price,
        (ARRAY_AGG(close_price ORDER BY date DESC))[1]    AS close_price,
        SUM(volume)                                       AS volume
    FROM stock_data
    GROUP BY company, date::date
)
SELECT
    company,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume,
    close_price / LAG(close_price) OVER w - 1                          AS daily_return,
    AVG(close_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)  AS moving_avg_7d,
    AVG(close_price) OVER (w ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) AS moving_avg_20d
FROM daily
WINDOW w AS (PARTITION BY company ORDER BY trade_date);
