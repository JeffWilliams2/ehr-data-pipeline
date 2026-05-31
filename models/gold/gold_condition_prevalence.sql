with conditions as (
    select * from {{ ref('silver_conditions') }}
),

patients as (
    select COUNT(DISTINCT patient_id) as total_patients
    from {{ ref('silver_patients') }}
),

condition_counts as (
    select
        icd10_code,
        condition_description,
        icd10_chapter,
        clinical_status,
        COUNT(DISTINCT patient_id)                          as patient_count,
        COUNT(*)                                            as total_diagnoses,
        AVG(condition_duration_days)                        as avg_duration_days,
        COUNT(*) FILTER (WHERE clinical_status = 'active') as active_count,
        COUNT(*) FILTER (WHERE clinical_status = 'resolved') as resolved_count
    from conditions
    group by icd10_code, condition_description, icd10_chapter, clinical_status
),

aggregated as (
    select
        icd10_code,
        MAX(condition_description) as condition_description,
        MAX(icd10_chapter)         as icd10_chapter,
        SUM(patient_count)         as patient_count,
        SUM(total_diagnoses)       as total_diagnoses,
        AVG(avg_duration_days)     as avg_duration_days,
        SUM(active_count)          as active_count,
        SUM(resolved_count)        as resolved_count
    from condition_counts
    group by icd10_code
)

select
    a.icd10_code,
    a.condition_description,
    a.icd10_chapter,
    a.patient_count,
    a.total_diagnoses,
    ROUND(a.patient_count * 100.0 / p.total_patients, 2) as prevalence_pct,
    a.active_count,
    a.resolved_count,
    ROUND(a.resolved_count * 100.0 / NULLIF(a.total_diagnoses, 0), 1) as resolution_rate_pct,
    ROUND(a.avg_duration_days, 0)                         as avg_duration_days,
    ROW_NUMBER() OVER (ORDER BY a.patient_count DESC)     as prevalence_rank
from aggregated a
cross join patients p
order by a.patient_count desc
