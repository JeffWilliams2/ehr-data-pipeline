with source as (
    select * from {{ ref('bronze_conditions') }}
)

select
    condition_id,
    patient_id,
    encounter_id,
    icd10_code,
    description                                             as condition_description,
    -- top-level ICD-10 chapter from first character block
    CASE
        WHEN icd10_code LIKE 'A%' OR icd10_code LIKE 'B%' THEN 'Infectious & Parasitic'
        WHEN icd10_code LIKE 'C%' OR icd10_code LIKE 'D0%'
          OR icd10_code LIKE 'D1%' OR icd10_code LIKE 'D2%'
          OR icd10_code LIKE 'D3%' OR icd10_code LIKE 'D4%' THEN 'Neoplasms'
        WHEN icd10_code LIKE 'E%' THEN 'Endocrine & Metabolic'
        WHEN icd10_code LIKE 'F%' THEN 'Mental & Behavioral'
        WHEN icd10_code LIKE 'G%' THEN 'Nervous System'
        WHEN icd10_code LIKE 'H0%' OR icd10_code LIKE 'H1%'
          OR icd10_code LIKE 'H2%' OR icd10_code LIKE 'H3%'
          OR icd10_code LIKE 'H4%' OR icd10_code LIKE 'H5%' THEN 'Eye & Adnexa'
        WHEN icd10_code LIKE 'H6%' OR icd10_code LIKE 'H7%'
          OR icd10_code LIKE 'H8%' OR icd10_code LIKE 'H9%' THEN 'Ear & Mastoid'
        WHEN icd10_code LIKE 'I%' THEN 'Circulatory System'
        WHEN icd10_code LIKE 'J%' THEN 'Respiratory System'
        WHEN icd10_code LIKE 'K%' THEN 'Digestive System'
        WHEN icd10_code LIKE 'L%' THEN 'Skin & Subcutaneous'
        WHEN icd10_code LIKE 'M%' THEN 'Musculoskeletal'
        WHEN icd10_code LIKE 'N%' THEN 'Genitourinary System'
        ELSE 'Other'
    END                                                     as icd10_chapter,
    LOWER(clinical_status)                                  as clinical_status,
    verification_status,
    {{ parse_date('onset_date') }}                          as onset_date,
    {{ parse_date('resolved_date') }}                       as resolved_date,
    CASE
        WHEN resolved_date IS NOT NULL
        THEN DATE_DIFF('day',
                {{ parse_date('onset_date') }},
                {{ parse_date('resolved_date') }})
        ELSE NULL
    END                                                     as condition_duration_days
from source
where condition_id is not null
  and patient_id   is not null
