select appid, snapshot_ts, price_initial_usd, price_final_usd
from {{ ref('stg_steam__app_details') }}
where price_final_usd > price_initial_usd