with latest_details as (
    select *
    from {{ ref('stg_steam__app_details') }}
    qualify row_number() over (partition by appid order by snapshot_ts desc) = 1
)

select
    g.appid,
    coalesce(d.game_name, g.name)   as game_name,
    g.segment,
    d.release_date,
    d.is_free,
    d.genres,
    d.developers,
    d.price_initial_usd             as list_price_usd
from {{ ref('games') }} g
left join latest_details d using (appid)