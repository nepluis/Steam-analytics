{% snapshot snap_game_prices %}

{{
    config(
        schema='snapshots',
        unique_key='appid',
        strategy='check',
        check_cols=['price_initial_usd', 'price_final_usd', 'discount_pct', 'is_free']
    )
}}

select
    appid,
    game_name,
    is_free,
    currency,
    price_initial_usd,
    price_final_usd,
    discount_pct,
    snapshot_ts as observed_at
from {{ ref('stg_steam__app_details') }}
qualify row_number() over (partition by appid order by snapshot_ts desc) = 1

{% endsnapshot %}