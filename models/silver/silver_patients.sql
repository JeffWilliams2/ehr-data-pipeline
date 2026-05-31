with source as (
    select * from {{ ref('bronze_patients') }}
)

select
    patient_id,
    first_name,
    last_name,
    first_name || ' ' || last_name                          as full_name,
    {{ parse_date('date_of_birth') }}                       as date_of_birth,
    DATE_DIFF('year',
        {{ parse_date('date_of_birth') }},
        CURRENT_DATE)                                       as age_years,
    CASE gender
        WHEN 'M' THEN 'Male'
        WHEN 'F' THEN 'Female'
        ELSE 'Unknown'
    END                                                     as gender,
    race,
    city,
    state,
    zip_code,
    UPPER(insurance_type)                                   as insurance_type,
    UPPER(marital_status)                                   as marital_status,
    CASE
        WHEN DATE_DIFF('year', {{ parse_date('date_of_birth') }}, CURRENT_DATE) < 18  THEN 'Under 18'
        WHEN DATE_DIFF('year', {{ parse_date('date_of_birth') }}, CURRENT_DATE) < 35  THEN '18-34'
        WHEN DATE_DIFF('year', {{ parse_date('date_of_birth') }}, CURRENT_DATE) < 50  THEN '35-49'
        WHEN DATE_DIFF('year', {{ parse_date('date_of_birth') }}, CURRENT_DATE) < 65  THEN '50-64'
        ELSE '65+'
    END                                                     as age_band
from source
where patient_id is not null
