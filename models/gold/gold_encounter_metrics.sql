with encounters as (
    select * from {{ ref('silver_encounters') }}
),

patients as (
    select * from {{ ref('silver_patients') }}
)

select
    e.encounter_year,
    e.encounter_month,
    e.encounter_class,
    e.encounter_class_label,
    p.insurance_type,
    p.age_band,
    p.gender,

    COUNT(DISTINCT e.encounter_id)              as encounter_count,
    COUNT(DISTINCT e.patient_id)                as unique_patients,
    ROUND(AVG(e.length_of_stay_days), 2)        as avg_los_days,
    MAX(e.length_of_stay_days)                  as max_los_days,
    SUM(e.length_of_stay_days)                  as total_los_days,
    COUNT(DISTINCT e.provider_id)               as unique_providers,

    -- utilization rate: encounters per unique patient
    ROUND(COUNT(DISTINCT e.encounter_id) * 1.0
          / NULLIF(COUNT(DISTINCT e.patient_id), 0), 2)  as encounters_per_patient

from encounters e
join patients p on e.patient_id = p.patient_id
group by
    e.encounter_year,
    e.encounter_month,
    e.encounter_class,
    e.encounter_class_label,
    p.insurance_type,
    p.age_band,
    p.gender
order by
    e.encounter_year,
    e.encounter_month,
    encounter_count desc
