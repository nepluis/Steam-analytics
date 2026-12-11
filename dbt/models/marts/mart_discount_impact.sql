with daily as (
    select
        appid,
        activity_date,
        peak_players,
        discount_pct,
        is_on_sale,
        case
            when is_on_sale
             and not coalesce(lag(is_on_sale) over (partition by appid order by activity_date), false)
            then 1 else 0
        end as is_sale_start
    from {{ ref('fct_game_daily') }}
),

episodes as (
    select
        *,
        sum(is_sale_start) over (
            partition by appid order by activity_date
            rows between unbounded preceding and current row
        ) as episode_seq
    from daily
),

sale_windows as (
    select
        appid,
        episode_seq,
        min(activity_date)   as sale_start,
        max(activity_date)   as sale_end,
        count(*)             as sale_days,
        max(discount_pct)    as max_discount_pct,
        avg(peak_players)    as avg_players_during
    from episodes
    where is_on_sale
    group by appid, episode_seq
),

baseline as (
    select
        s.appid,
        s.episode_seq,
        avg(d.peak_players) as avg_players_before,
        count(*)            as baseline_days_observed
    from sale_windows s
    join daily d
      on d.appid = s.appid
     and d.activity_date between date_sub(s.sale_start, {{ var('baseline_days') }})
                             and date_sub(s.sale_start, 1)
     and not d.is_on_sale
    group by s.appid, s.episode_seq
)

select
    s.appid,
    g.game_name,
    g.segment,
    s.sale_start,
    s.sale_end,
    s.sale_days,
    s.max_discount_pct,
    b.avg_players_before,
    s.avg_players_during,
    try_divide(s.avg_players_during - b.avg_players_before, b.avg_players_before) as player_lift_pct,
    b.baseline_days_observed
from sale_windows s
left join baseline b using (appid, episode_seq)
left join {{ ref('dim_games') }} g using (appid)