#!/bin/bash
# Check database sizes

mysql -uroot -pAdminMysqlAutoTrd@2024 -e "
SELECT 
    table_name, 
    ROUND(data_length/1024/1024,2) AS 'Data_MB', 
    ROUND(index_length/1024/1024,2) AS 'Index_MB', 
    ROUND((data_length+index_length)/1024/1024,2) AS 'Total_MB', 
    table_rows AS 'Rows' 
FROM information_schema.tables 
WHERE table_schema='crypto_ai' 
ORDER BY (data_length+index_length) DESC;
"
