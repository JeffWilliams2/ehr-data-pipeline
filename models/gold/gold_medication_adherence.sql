with medications as (
    select * from {{ ref('silver_medications') }}
),

patients as (
    select * from {{ ref('silver_patients') }}
)

select
    m.icd10_reason,
    m.reason_description,
    m.medication_name,
    m.drug_class,
    p.insurance_type,
    p.age_band,
    p.gender,

    COUNT(DISTINCT m.medication_id)             as prescription_count,
    COUNT(DISTINCT m.patient_id)                as patient_count,
    SUM(CASE WHEN m.is_active THEN 1 ELSE 0 END) as active_count,
    SUM(CASE WHEN NOT m.is_active THEN 1 ELSE 0 END) as stopped_count,

    ROUND(
        SUM(CASE WHEN m.is_active THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0), 1
    )                                           as active_rate_pct,

    ROUND(AVG(m.days_on_medication), 0)         as avg_days_on_medication,
    ROUND(
        AVG(m.days_on_medication)
        FILTER (WHERE m.is_active), 0
    )                                           as avg_days_active_scripts,
    ROUND(
        AVG(m.days_on_medication)
        FILTER (WHERE NOT m.is_active), 0
    )                                           as avg_days_stopped_scripts

from medications m
join patients p on m.patient_id = p.patient_id
group by
    m.icd10_reason,
    m.reason_description,
    m.medication_name,
    m.drug_class,
    p.insurance_type,
    p.age_band,
    p.gender
order by
    prescription_count desc
