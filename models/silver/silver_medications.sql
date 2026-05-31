with source as (
    select * from {{ ref('bronze_medications') }}
)

select
    medication_id,
    patient_id,
    encounter_id,
    medication_code,
    medication_name,
    icd10_reason,
    reason_description,
    LOWER(status)                                           as status,
    {{ parse_date('start_date') }}                          as start_date,
    {{ parse_date('stop_date') }}                           as stop_date,
    CASE
        WHEN stop_date IS NOT NULL
        THEN DATE_DIFF('day',
                {{ parse_date('start_date') }},
                {{ parse_date('stop_date') }})
        ELSE DATE_DIFF('day',
                {{ parse_date('start_date') }},
                CURRENT_DATE)
    END                                                     as days_on_medication,
    CASE
        WHEN status = 'active'  THEN TRUE
        ELSE FALSE
    END                                                     as is_active,
    -- drug class derived from common name patterns
    CASE
        WHEN medication_name ILIKE '%statin%'
          OR medication_name ILIKE 'Atorvastatin%'
          OR medication_name ILIKE 'Rosuvastatin%'       THEN 'Statin'
        WHEN medication_name ILIKE 'Metformin%'          THEN 'Biguanide'
        WHEN medication_name ILIKE 'Lisinopril%'
          OR medication_name ILIKE 'Enalapril%'          THEN 'ACE Inhibitor'
        WHEN medication_name ILIKE 'Amlodipine%'         THEN 'Calcium Channel Blocker'
        WHEN medication_name ILIKE 'Albuterol%'          THEN 'Beta-2 Agonist'
        WHEN medication_name ILIKE 'Fluticasone%'        THEN 'Corticosteroid Inhaler'
        WHEN medication_name ILIKE 'Sertraline%'
          OR medication_name ILIKE 'Escitalopram%'       THEN 'SSRI'
        WHEN medication_name ILIKE 'Warfarin%'
          OR medication_name ILIKE 'Apixaban%'           THEN 'Anticoagulant'
        WHEN medication_name ILIKE 'Levothyroxine%'      THEN 'Thyroid Hormone'
        WHEN medication_name ILIKE 'Omeprazole%'
          OR medication_name ILIKE 'Pantoprazole%'       THEN 'PPI'
        WHEN medication_name ILIKE 'Ibuprofen%'
          OR medication_name ILIKE 'Naproxen%'           THEN 'NSAID'
        WHEN medication_name ILIKE 'Furosemide%'         THEN 'Loop Diuretic'
        WHEN medication_name ILIKE 'Metoprolol%'         THEN 'Beta Blocker'
        WHEN medication_name ILIKE 'Buspirone%'          THEN 'Anxiolytic'
        WHEN medication_name ILIKE 'Tiotropium%'         THEN 'Anticholinergic'
        WHEN medication_name ILIKE 'Phentermine%'        THEN 'Appetite Suppressant'
        WHEN medication_name ILIKE 'Aspirin%'            THEN 'Antiplatelet'
        ELSE 'Other'
    END                                                     as drug_class
from source
where medication_id is not null
  and patient_id    is not null
