with source as (
    select * from {{ ref('bronze_encounters') }}
)

select
    encounter_id,
    patient_id,
    provider_id,
    LOWER(encounter_class)                                  as encounter_class,
    encounter_type,
    reason_description,
    {{ parse_date('start_date') }}                          as start_date,
    {{ parse_date('end_date') }}                            as end_date,
    DATE_DIFF('day',
        {{ parse_date('start_date') }},
        {{ parse_date('end_date') }})                       as length_of_stay_days,
    EXTRACT('year' FROM {{ parse_date('start_date') }})     as encounter_year,
    EXTRACT('month' FROM {{ parse_date('start_date') }})    as encounter_month,
    CASE LOWER(encounter_class)
        WHEN 'inpatient'   THEN 'Inpatient'
        WHEN 'emergency'   THEN 'Emergency'
        WHEN 'ambulatory'  THEN 'Ambulatory'
        WHEN 'wellness'    THEN 'Wellness'
        WHEN 'urgentcare'  THEN 'Urgent Care'
        ELSE 'Other'
    END                                                     as encounter_class_label
from source
where encounter_id is not null
  and patient_id   is not null
