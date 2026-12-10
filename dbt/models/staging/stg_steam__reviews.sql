with source as (
    select * from {{ source('steam', 'reviews') }}
),

typed as (
    select
        cast(appid as int)              as appid,
        cast(snapshot_ts as timestamp)  as snapshot_ts,
        cast(snapshot_date as date)     as snapshot_date,
        cast(review_score as int)       as review_score,
        review_score_desc,
        cast(total_positive as bigint)  as total_positive,
        cast(total_negative as bigint)  as total_negative,
        cast(total_reviews as bigint)   as total_reviews,
        _ingested_at
    from source
)

select
    *,
    try_divide(total_positive, total_positive + total_negative) as positive_ratio
from typed
qualify row_number() over (partition by appid, snapshot_ts order by _ingested_at desc) = 1