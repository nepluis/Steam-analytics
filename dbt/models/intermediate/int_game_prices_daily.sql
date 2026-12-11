with history as (
    select
        appid,
        price_initial_usd,
        price_final_usd,
        discount_pct,
        is_free,
        cast(dbt_valid_from as date)                                as valid_from,
        cast(coalesce(dbt_valid_to, current_timestamp()) as date)   as valid_to
    from {{ ref('snap_game_prices') }}
),

expanded as (
    select
        appid,
        explode(sequence(valid_from, valid_to, interval 1 day)) as price_date,
        price_initial_usd,
        price_final_usd,
        discount_pct,
        is_free,
        valid_from
    from history
)

select
    appid,
    price_date,
    price_initial_usd,
    price_final_usd,
    discount_pct,
    is_free,
    discount_pct > 0 as is_on_sale
from expanded
qualify row_number() over (partition by appid, price_date order by valid_from desc) = 1