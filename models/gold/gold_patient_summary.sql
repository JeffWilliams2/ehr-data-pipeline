with patients as (
    select * from {{ ref('silver_patients') }}
),

conditions as (
    select
        patient_id,
        COUNT(*)                                            as total_conditions,
        COUNT(*) FILTER (WHERE clinical_status = 'active') as active_conditions,
        MIN(onset_date)                                     as first_condition_date,
        -- flag for high-burden chronic conditions
        MAX(CASE WHEN icd10_code = 'I10'    THEN 1 ELSE 0 END) as has_hypertension,
        MAX(CASE WHEN icd10_code = 'E11.9'  THEN 1 ELSE 0 END) as has_diabetes,
        MAX(CASE WHEN icd10_code = 'E78.5'  THEN 1 ELSE 0 END) as has_hyperlipidemia,
        MAX(CASE WHEN icd10_code LIKE 'F%'  THEN 1 ELSE 0 END) as has_mental_health_dx
    from {{ ref('silver_conditions') }}
    group by patient_id
),

encounters as (
    select
        patient_id,
        COUNT(*)                                                as total_encounters,
        COUNT(*) FILTER (WHERE encounter_class = 'emergency')  as er_visits,
        COUNT(*) FILTER (WHERE encounter_class = 'inpatient')  as inpatient_stays,
        COUNT(*) FILTER (WHERE encounter_class = 'wellness')   as wellness_visits,
        MAX(start_date)                                        as last_encounter_date,
        MIN(start_date)                                        as first_encounter_date,
        SUM(length_of_stay_days)                               as total_los_days
    from {{ ref('silver_encounters') }}
    group by patient_id
),

medications as (
    select
        patient_id,
        COUNT(*)                                               as total_medications,
        COUNT(*) FILTER (WHERE is_active)                      as active_medications,
        AVG(days_on_medication)                                as avg_days_on_medication
    from {{ ref('silver_medications') }}
    group by patient_id
)

select
    p.patient_id,
    p.full_name,
    p.date_of_birth,
    p.age_years,
    p.age_band,
    p.gender,
    p.race,
    p.city,
    p.state,
    p.insurance_type,
    p.marital_status,

    COALESCE(c.total_conditions,   0)   as total_conditions,
    COALESCE(c.active_conditions,  0)   as active_conditions,
    COALESCE(c.has_hypertension,   0)   as has_hypertension,
    COALESCE(c.has_diabetes,       0)   as has_diabetes,
    COALESCE(c.has_hyperlipidemia, 0)   as has_hyperlipidemia,
    COALESCE(c.has_mental_health_dx, 0) as has_mental_health_dx,
    c.first_condition_date,

    COALESCE(e.total_encounters,   0)   as total_encounters,
    COALESCE(e.er_visits,          0)   as er_visits,
    COALESCE(e.inpatient_stays,    0)   as inpatient_stays,
    COALESCE(e.wellness_visits,    0)   as wellness_visits,
    COALESCE(e.total_los_days,     0)   as total_los_days,
    e.last_encounter_date,
    e.first_encounter_date,

    COALESCE(m.total_medications,  0)   as total_medications,
    COALESCE(m.active_medications, 0)   as active_medications,
    ROUND(COALESCE(m.avg_days_on_medication, 0), 1) as avg_days_on_medication,

    -- risk tier based on chronic burden
    CASE
        WHEN COALESCE(c.active_conditions, 0) >= 4
          OR COALESCE(e.er_visits, 0) >= 3       THEN 'High'
        WHEN COALESCE(c.active_conditions, 0) >= 2
          OR COALESCE(e.er_visits, 0) >= 1       THEN 'Medium'
        ELSE 'Low'
    END                                                    as risk_tier

from patients p
left join conditions  c using (patient_id)
left join encounters  e using (patient_id)
left join medications m using (patient_id)
