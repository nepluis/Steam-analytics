with source as (
    select * from {{ source('steam', 'app_details') }}
    where success = true
),

typed as (
    select
        cast(appid as int)                                   as appid,
        cast(snapshot_ts as timestamp)                       as snapshot_ts,
        cast(snapshot_date as date)                          as snapshot_date,
        name                                                 as game_name,
        coalesce(cast(is_free as boolean), false)            as is_free,
        currency,
        cast(price_initial_cents as decimal(10, 2)) / 100    as price_initial_usd,
        cast(price_final_cents as decimal(10, 2)) / 100      as price_final_usd,
        coalesce(cast(discount_percent as int), 0)           as discount_pct,
        cast(coalesce(
            try_to_timestamp(release_date_raw, 'MMM d, yyyy'),
            try_to_timestamp(release_date_raw, 'd MMM, yyyy')
        ) as date)                                           as release_date,
        coalesce(cast(coming_soon as boolean), false)        as is_coming_soon,
        genres,
        developers,
        cast(recommendations_total as bigint)                as recommendations_total,
        _ingested_at
    from source
)

select * from typed
qualify row_number() over (partition by appid, snapshot_ts order by _ingested_at desc) = 1