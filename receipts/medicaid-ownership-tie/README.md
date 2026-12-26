# Medicaid ownership-tie receipts: stranger verification

A buyer does not have to trust a reported total. The dollar figure on each receipt is a sum over a public HHS file. Download that file, check the hash, and rerun the query.

## Public source

- Dataset page: https://opendata.hhs.gov/datasets/medicaid-provider-spending/
- Parquet: https://stopendataprod.blob.core.windows.net/datasets/medicaid-provider-spending/2026-02-09/dataset/medicaid-provider-spending.parquet
- Size: 3,072,545,478 bytes
- HHS page checksum, and the blob metadata `x-ms-meta-sha256`: `f646d426126638dd0177cb14a86bfe7d7e9ed6b081a3e1c270bfe5070fb3fb94`
- Last-Modified on the blob: Mon, 06 Apr 2026 14:14:20 GMT
- Coverage: January 2018 through December 2024
- Rows in the file used here: 238,015,729

The `extracts/` files are the billing-NPI rows copied from that parquet. They are a convenience copy. The public parquet and its SHA-256 are the source of truth.

## Check the public file

```bash
curl -L -o medicaid-provider-spending.parquet \
  https://stopendataprod.blob.core.windows.net/datasets/medicaid-provider-spending/2026-02-09/dataset/medicaid-provider-spending.parquet
sha256sum medicaid-provider-spending.parquet
```

The hash must equal `f646d426126638dd0177cb14a86bfe7d7e9ed6b081a3e1c270bfe5070fb3fb94`.

## Rerun the sums

Each exclusion date falls inside a month, and the spending file is monthly. The headline window starts the month after the exclusion month.

```sql
-- Thera-Play Pediatrics, billing NPI 1851558738
-- Erin Byrd Oliver excluded 2019-02-20
SELECT COUNT(*) AS rows,
       SUM(TOTAL_CLAIM_LINES) AS claim_lines,
       ROUND(SUM(TOTAL_PAID), 2) AS paid
FROM read_parquet('medicaid-provider-spending.parquet')
WHERE BILLING_PROVIDER_NPI_NUM = '1851558738'
  AND CLAIM_FROM_MONTH > '2019-02';
-- 1360 rows, 104532 claim lines, 7936421.78

-- Can-Teens Foundation, billing NPI 1801568092
-- Delores Jordan excluded 2024-04-18
SELECT COUNT(*) AS rows,
       SUM(TOTAL_CLAIM_LINES) AS claim_lines,
       ROUND(SUM(TOTAL_PAID), 2) AS paid
FROM read_parquet('medicaid-provider-spending.parquet')
WHERE BILLING_PROVIDER_NPI_NUM = '1801568092'
  AND CLAIM_FROM_MONTH > '2024-04';
-- 34 rows, 16965 claim lines, 1322274.56

-- Recovery Street Central LLC, billing NPI 1174132542
-- Terry Hill LEIE exclusion 2022-04-20
-- Proof of method: the 2025 indictment names this post-exclusion payment stream
SELECT COUNT(*) AS rows,
       SUM(TOTAL_CLAIM_LINES) AS claim_lines,
       ROUND(SUM(TOTAL_PAID), 2) AS paid
FROM read_parquet('medicaid-provider-spending.parquet')
WHERE BILLING_PROVIDER_NPI_NUM = '1174132542'
  AND CLAIM_FROM_MONTH > '2022-04';
-- 256 rows, 103075 claim lines, 15282835.53
```

The same SQL runs against the matching CSV in `extracts/`. `python3 verify.py` checks the extract hashes and reprints these sums. Pass the downloaded parquet path to also check the public-file hash:

```bash
python3 verify.py
python3 verify.py /path/to/medicaid-provider-spending.parquet
```

## Receipt status

| Receipt | Billing NPI | Headline paid | Status |
| --- | --- | --- | --- |
| Thera-Play Pediatrics | 1851558738 | $7,936,421.78 | Confirmed ownership tie |
| Can-Teens Foundation | 1801568092 | $1,322,274.56 | Confirmed ownership tie |
| Recovery Street Central LLC | 1174132542 | $15,282,835.53 | Proof of method; indictment names the stream |
| Cornerstone Herkimer | 1588100986 | $5,442,684.46 | Proof of method; 2024 settlement names the stream |
| Alpha Care Medical | 1417409905 | $1,610,121.93 | Proof of method; 2026 complaint names the stream |

Precedent queries, same monthly rule:

```sql
-- Cornerstone Herkimer, Ward Halverson excluded by New York on 2017-05-01
SELECT ROUND(SUM(TOTAL_PAID), 2)
FROM read_parquet('medicaid-provider-spending.parquet')
WHERE BILLING_PROVIDER_NPI_NUM = '1588100986'
  AND CLAIM_FROM_MONTH > '2017-05';
-- 5442684.46

-- Alpha Care Medical, Nihar Gala suspended by California on 2021-02-10
SELECT ROUND(SUM(TOTAL_PAID), 2)
FROM read_parquet('medicaid-provider-spending.parquet')
WHERE BILLING_PROVIDER_NPI_NUM = '1417409905'
  AND CLAIM_FROM_MONTH > '2021-02';
-- 1610121.93
```

## Extract hashes

See `MANIFEST.sha256`.
