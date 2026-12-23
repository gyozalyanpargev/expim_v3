-- Revenue and expenses by marketplace and product; FIFO COGS calculated in Python
SELECT market,product,SUM(qty*price) AS revenue,SUM(commission+logistics+ads) AS expenses
FROM sales WHERE day BETWEEN :start AND :end GROUP BY market,product;
