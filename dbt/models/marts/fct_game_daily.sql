{{
    config(
        materialized='incremental',
        incremental_strategy='merge',
        unique_key=['appid', 'activity_date'],
        on_schema_change='append_new_columns'
    )
}}

with players as (
    select
        appid,
        snapshot_date            as activity_date,
        max(player_count)        as peak_players,
        avg(player_count)        as avg_players,
        count(*)                 as samples
    from {{ ref('stg_steam__players') }}
    {% if is_incremental() %}
    where snapshot_date >= (
        select date_sub(max(activity_date), {{ var('incremental_lookback_days') }}) from {{ this }}
    )
    {% endif %}
    group by appid, snapshot_date
),

reviews as (
    select appid, snapshot_date, total_reviews, positive_ratio
    from {{ ref('stg_steam__reviews') }}
    qualify row_number() over (partition by appid, snapshot_date order by snapshot_ts desc) = 1
)

select
    p.appid,
    p.activity_date,
    p.peak_players,
    p.avg_players,
    p.samples,
    pr.price_final_usd,
    pr.discount_pct,
    coalesce(pr.is_on_sale, false) as is_on_sale,
    r.total_reviews,
    r.positive_ratio,
    current_timestamp()            as _loaded_at
from players p
left join {{ ref('int_game_prices_daily') }} pr
    on p.appid = pr.appid and p.activity_date = pr.price_date
left join reviews r
    on p.appid = r.appid and p.activity_date = r.snapshot_date