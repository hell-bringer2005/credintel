# RBI card market statistics

Official source: https://www.rbi.org.in/Scripts/ATMView.aspx

Use monthly bank-wise ATM/POS/card statistics downloaded from RBI, not fabricated transaction records. Preserve the original workbook, reporting month, source URL and download date. This dataset measures aggregate bank activity and cannot establish personal spending patterns or card-specific reward terms.

Normalized CSV contract (`rbi_card_monthly.csv`): month (YYYY-MM), bank, credit_cards_outstanding, pos_transactions_count, pos_value_inr, online_transactions_count, online_value_inr, source_url. Map the actual workbook headings and convert reported monetary units explicitly. Never interpret blank or unavailable values as zero. Validate unique month/bank pairs and nonnegative counts. Do not combine totals with bank rows. No RBI rows are bundled yet; download and verify the original monthly workbooks before publishing analytics.

Card-specific fees and rewards require issuer MITC and reward terms; the existing third-party catalogue is not an official issuer source.
