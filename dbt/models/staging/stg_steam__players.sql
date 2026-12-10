with source as (
    select * from {{ source('steam', 'players') }}
),

typed as (
    select
        cast(appid as int)              as appid,
        cast(snapshot_ts as timestamp)  as snapshot_ts,
        cast(snapshot_date as date)     as snapshot_date,
        cast(player_count as int)       as player_count,
        cast(api_result as int)         as api_result,
        run_id,
        _ingested_at
    from source
)

select * from typed
where api_result = 1
qualify row_number() over (partition by appid, snapshot_ts order by _ingested_at desc) = 1