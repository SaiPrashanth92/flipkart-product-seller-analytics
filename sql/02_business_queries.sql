USE flipkart_analytics;

-- 1. Total number of product listings and average customer rating
SELECT
    COUNT(*) AS total_listings,
    ROUND(AVG(rating), 2) AS avg_customer_rating
FROM flipkart_other_products;

-- 2. Minimum, maximum, and average retail price
SELECT
    ROUND(MIN(retail_price), 2) AS min_retail_price,
    ROUND(MAX(retail_price), 2) AS max_retail_price,
    ROUND(AVG(retail_price), 2) AS avg_retail_price
FROM flipkart_other_products;

-- 3. Minimum, maximum, and average calculated discount percentage
SELECT
    ROUND(MIN(discount_percentage), 2) AS min_discount_pct,
    ROUND(MAX(discount_percentage), 2) AS max_discount_pct,
    ROUND(AVG(discount_percentage), 2) AS avg_discount_pct
FROM flipkart_other_products;

-- 4. Products with calculated discount percentage greater than 30%
SELECT
    product_id,
    product_name,
    category,
    sub_category,
    retail_price,
    discount_price,
    discount_percentage
FROM flipkart_other_products
WHERE discount_percentage > 30
ORDER BY discount_percentage DESC;

-- 5. Products with a customer rating of 4.0 or higher
SELECT
    product_id,
    product_name,
    category,
    brand,
    rating,
    rating_category,
    num_reviews
FROM flipkart_other_products
WHERE rating >= 4.0
ORDER BY rating DESC, num_reviews DESC;

-- 6. Number of product listings in each category and subcategory
SELECT
    category,
    sub_category,
    COUNT(*) AS listing_count
FROM flipkart_other_products
GROUP BY category, sub_category
ORDER BY category, listing_count DESC;

-- 7. Average calculated discount percentage for each category
SELECT
    category,
    COUNT(*) AS total_listings,
    ROUND(AVG(discount_percentage), 2) AS avg_discount_pct
FROM flipkart_other_products
GROUP BY category
ORDER BY avg_discount_pct DESC;

-- 8. Categories having more than 100 product listings
SELECT
    category,
    COUNT(*) AS total_listings
FROM flipkart_other_products
GROUP BY category
HAVING COUNT(*) > 100
ORDER BY total_listings DESC;

-- 9. Brands having more than 10 product listings
SELECT
    brand,
    COUNT(*) AS total_listings
FROM flipkart_other_products
GROUP BY brand
HAVING COUNT(*) > 10
ORDER BY total_listings DESC;

-- 10. Top 10 products with the highest calculated discount percentage
SELECT
    product_id,
    product_name,
    category,
    sub_category,
    brand,
    retail_price,
    discount_price,
    discount_percentage
FROM flipkart_other_products
ORDER BY discount_percentage DESC
LIMIT 10;

-- 11. Compare sellers by average product rating and total customer review count
SELECT
    seller_name,
    COUNT(*) AS total_listings,
    ROUND(AVG(rating), 2) AS avg_product_rating,
    SUM(num_reviews) AS total_reviews
FROM flipkart_other_products
GROUP BY seller_name
ORDER BY total_reviews DESC;

-- 12. Sellers whose listed products have more than 10,000 customer reviews in total
SELECT
    seller_name,
    COUNT(*) AS total_listings,
    ROUND(AVG(rating), 2) AS avg_product_rating,
    SUM(num_reviews) AS total_reviews
FROM flipkart_other_products
GROUP BY seller_name
HAVING SUM(num_reviews) > 10000
ORDER BY total_reviews DESC;

-- 13. Products whose discount price is higher than the average discount price (Subquery)
SELECT
    product_id,
    product_name,
    category,
    sub_category,
    brand,
    discount_price
FROM flipkart_other_products
WHERE discount_price > (
    SELECT AVG(discount_price)
    FROM flipkart_other_products
)
ORDER BY discount_price DESC;

-- 14. Combine records from multiple product tables using UNION ALL
SELECT
    product_id,
    product_name,
    brand,
    retail_price,
    discount_price,
    rating,
    num_reviews,
    NULL AS product_url
FROM flipkart_other_products

UNION ALL

SELECT
    product_id,
    product_name,
    brand,
    retail_price,
    discount_price,
    rating,
    num_reviews,
    product_url
FROM category_catalog;

-- 15. Create a seller-summary VIEW and join it to product listings using seller_name
CREATE OR REPLACE VIEW vw_seller_summary AS
SELECT
    seller_name,
    COUNT(*) AS seller_total_listings,
    ROUND(AVG(rating), 2) AS seller_avg_rating,
    SUM(num_reviews) AS seller_total_reviews
FROM flipkart_other_products
GROUP BY seller_name;

SELECT
    p.product_name,
    p.rating AS product_rating,
    p.num_reviews AS review_count,
    p.stock_status,
    s.seller_avg_rating,
    s.seller_total_reviews
FROM flipkart_other_products p
LEFT JOIN vw_seller_summary s
    ON p.seller_name = s.seller_name
ORDER BY s.seller_total_reviews DESC, p.rating DESC, p.num_reviews DESC;
EOF

#ls -lh "$TARGET_DIR/02_business_queries.sql"



