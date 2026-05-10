import streamlit as st
import pandas as pd

st.title("Mail Retention Dashboard")

# -------------------------
# Load data
# -------------------------

df = pd.read_csv("Tesk_Task___Mail_Retention.csv", sep=";")

with st.expander("View raw dataset"):
    st.dataframe(df.head())

# -------------------------
# Data preparation
# -------------------------

df['is_delivered'] = df['delivery_ts'].notna()

df['is_read'] = df['read_ts'].notna()

df['is_clicked'] = df['click_ts'].notna()

df['has_total_credits'] = df['total_credits'].fillna(0) > 0

df['has_not_free_credits'] = df['not_free_credits'].fillna(0) > 0

# -------------------------
# KPI calculations
# -------------------------

total_emails = len(df)

delivery_rate = round(df['is_delivered'].mean() * 100, 2)

read_rate = round(df['is_read'].mean() * 100, 2)

click_rate = round(df['is_clicked'].mean() * 100, 2)

buyers_share = round((df['buyer'] == 'Buyer').mean() * 100, 2)

total_credits = round(df['total_credits'].sum(), 0)

# -------------------------
# KPI cards
# -------------------------

st.subheader("📊 Main KPIs")

col1, col2, col3 = st.columns(3)

col1.metric("Total Emails", f"{total_emails:,}")

col2.metric("Delivery Rate", f"{delivery_rate}%")

col3.metric("Read Rate", f"{read_rate}%")

col4, col5, col6 = st.columns(3)

col4.metric("Click Rate", f"{click_rate}%")

col5.metric("Buyers Share", f"{buyers_share}%")

col6.metric("Total Credits", f"{int(total_credits):,}")

# -------------------------
# Email funnel
# -------------------------

st.subheader("📩 Email Funnel")

funnel = pd.DataFrame({
    'stage': [
        'Sent',
        'Delivered',
        'Read',
        'Clicked',
        'Spent Credits'
    ],
    'count': [
        len(df),
        df['is_delivered'].sum(),
        df['is_read'].sum(),
        df['is_clicked'].sum(),
        df['has_total_credits'].sum()
    ]
})

funnel['share_from_sent_%'] = round(
    funnel['count'] / funnel.loc[0, 'count'] * 100,
    2
)

funnel_display = funnel.copy()

funnel_display.columns = [
    'Stage',
    'Users',
    'Share from Sent (%)'
]

funnel_display['Users'] = funnel_display['Users'].map(
    lambda x: f"{x:,.0f}"
)

funnel_display['Share from Sent (%)'] = funnel_display[
    'Share from Sent (%)'
].map(
    lambda x: f"{x:.2f}%"
)

with st.expander("View funnel table"):
    st.dataframe(
        funnel_display,
        use_container_width=True,
        hide_index=True
    )

st.bar_chart(
    funnel.set_index('stage')['share_from_sent_%']
)

st.info(
    "Main drop-off is observed after email delivery: only a part of delivered emails are read, and an even smaller share leads to clicks and credit spending."
)

# -------------------------
# Monitoring
# -------------------------

st.subheader("📈 Monitoring: Daily Metrics Trend")

df['date'] = pd.to_datetime(df['date'], dayfirst=True, errors='coerce')

min_date = df['date'].min()
max_date = df['date'].max()

date_range = st.date_input(
    "Select period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if len(date_range) == 2:

    start_date, end_date = date_range

    filtered_df = df[
        (df['date'] >= pd.to_datetime(start_date)) &
        (df['date'] <= pd.to_datetime(end_date))
    ]

    daily_metrics = filtered_df.groupby('date').agg(
        emails=('delivery_id', 'count'),
        delivered=('is_delivered', 'sum'),
        read=('is_read', 'sum'),
        clicked=('is_clicked', 'sum'),
        total_credits=('total_credits', 'sum')
    ).reset_index()

    daily_metrics['delivery_rate_%'] = round(
        daily_metrics['delivered'] / daily_metrics['emails'] * 100,
        2
    )

    daily_metrics['read_rate_%'] = round(
        daily_metrics['read'] / daily_metrics['delivered'] * 100,
        2
    )

    daily_metrics['click_rate_%'] = round(
        daily_metrics['clicked'] / daily_metrics['delivered'] * 100,
        2
    )

    metric_to_plot = st.selectbox(
        "Select metric for trend",
        [
            'delivery_rate_%',
            'read_rate_%',
            'click_rate_%',
            'total_credits'
        ]
    )

    st.line_chart(
        daily_metrics.set_index('date')[metric_to_plot]
    )

    with st.expander("View detailed daily metrics table"):
        st.dataframe(
            daily_metrics,
            use_container_width=True,
            hide_index=True
        )

    # -------------------------
    # Alerts
    # -------------------------

    latest_value = daily_metrics[metric_to_plot].iloc[-1]
    previous_value = daily_metrics[metric_to_plot].iloc[-2]

    change_pct = round(
        ((latest_value - previous_value) / previous_value) * 100,
        2
    )

    st.subheader("🚨 Metric Alert")

    if change_pct <= -15:

        st.error(
            f"Critical drop detected in {metric_to_plot}: {change_pct}% vs previous day"
        )

    elif change_pct >= 15:

        st.success(
            f"Strong growth detected in {metric_to_plot}: +{change_pct}% vs previous day"
        )

    else:

        st.info(
            f"No critical changes detected in {metric_to_plot}. Change vs previous day: {change_pct}%"
        )

# -------------------------
# Buyer vs Not Buyer
# -------------------------

st.subheader("👥 Buyer vs Not Buyer")

buyer_analysis = df.groupby('buyer').agg(
    emails=('delivery_id', 'count'),
    users=('user_id', 'nunique'),
    delivered=('is_delivered', 'sum'),
    read=('is_read', 'sum'),
    clicked=('is_clicked', 'sum'),
    total_credits_sum=('total_credits', 'sum')
).reset_index()

buyer_analysis['read_rate_%'] = round(
    buyer_analysis['read'] / buyer_analysis['delivered'] * 100,
    2
)

buyer_analysis['click_rate_%'] = round(
    buyer_analysis['clicked'] / buyer_analysis['delivered'] * 100,
    2
)

buyer_analysis['click_to_open_rate_%'] = round(
    buyer_analysis['clicked'] / buyer_analysis['read'] * 100,
    2
)

buyer_display = buyer_analysis.copy()

buyer_display.columns = [
    'Segment',
    'Emails',
    'Users',
    'Delivered',
    'Read',
    'Clicked',
    'Total Credits',
    'Read Rate (%)',
    'Click Rate (%)',
    'Click-to-Open Rate (%)'
]

for col in ['Emails', 'Users', 'Delivered', 'Read', 'Clicked', 'Total Credits']:
    buyer_display[col] = buyer_display[col].map(lambda x: f"{x:,.0f}")

for col in ['Read Rate (%)', 'Click Rate (%)', 'Click-to-Open Rate (%)']:
    buyer_display[col] = buyer_display[col].map(lambda x: f"{x:.2f}%")

with st.expander("View Buyer vs Not Buyer table"):
    st.dataframe(
        buyer_display,
        use_container_width=True,
        hide_index=True
    )

# -------------------------
# Buyer vs Not Buyer chart
# -------------------------


import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(9, 5))

stages = funnel['stage']
values = funnel['share_from_sent_%']

colors = [
    '#7C4DFF',   # purple
    '#00C2FF',   # blue
    '#00E676',   # green
    '#FFB300',   # orange
    '#FF5252'    # red
]

bars = ax.bar(
    stages,
    values,
    color=colors,
    width=0.6
)

# Dark стиль
fig.patch.set_facecolor('#0E1117')
ax.set_facecolor('#0E1117')

# Заголовок
ax.set_title(
    'Email Funnel Conversion',
    fontsize=18,
    fontweight='bold',
    color='white',
    pad=20
)

# Підписи осей
ax.set_ylabel(
    'Share from Sent (%)',
    fontsize=11,
    color='white'
)

# Колір тексту
ax.tick_params(axis='x', colors='white', labelsize=11)
ax.tick_params(axis='y', colors='white')

# Grid
ax.grid(
    axis='y',
    linestyle='--',
    alpha=0.15,
    color='white'
)

# Прибираємо рамки
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

ax.spines['left'].set_color('#444')
ax.spines['bottom'].set_color('#444')

# Красиві значення над стовпцями
for bar, value in zip(bars, values):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        value + 1,
        f'{value:.2f}',
        ha='center',
        color='white',
        fontsize=10,
        fontweight='bold'
    )

plt.tight_layout()

st.pyplot(fig)

# -------------------------
# Response Type Analysis
# -------------------------

st.subheader("✉️ Response Type Performance")

response_analysis = df.groupby(['buyer', 'response']).agg(
    emails=('delivery_id', 'count'),
    users=('user_id', 'nunique'),
    delivered=('is_delivered', 'sum'),
    read=('is_read', 'sum'),
    clicked=('is_clicked', 'sum'),
    total_credits_sum=('total_credits', 'sum')
).reset_index()

response_analysis['read_rate_%'] = round(
    response_analysis['read'] / response_analysis['delivered'] * 100,
    2
)

response_analysis['click_rate_%'] = round(
    response_analysis['clicked'] / response_analysis['delivered'] * 100,
    2
)

response_analysis['click_to_open_rate_%'] = round(
    response_analysis['clicked'] / response_analysis['read'] * 100,
    2
)

buyers_response = response_analysis[
    response_analysis['buyer'] == 'Buyer'
].sort_values('click_rate_%', ascending=True)

# table hidden in expander
with st.expander("View response type table"):
    st.dataframe(
        response_analysis,
        use_container_width=True,
        hide_index=True
    )

# -------------------------
# Response Type Chart for Buyers
# -------------------------

fig, ax = plt.subplots(figsize=(9, 5))

colors = [
    '#7C4DFF',
    '#00C2FF',
    '#00E676'
]

ax.barh(
    buyers_response['response'],
    buyers_response['click_rate_%'],
    color=colors[:len(buyers_response)]
)

fig.patch.set_facecolor('#0E1117')
ax.set_facecolor('#0E1117')

ax.set_title(
    'Click Rate by Email Type for Buyers',
    fontsize=17,
    fontweight='bold',
    color='white',
    pad=18
)

ax.set_xlabel(
    'Click Rate (%)',
    fontsize=11,
    color='white'
)

ax.set_ylabel(
    'Email Type',
    fontsize=11,
    color='white'
)

ax.tick_params(axis='x', colors='white')
ax.tick_params(axis='y', colors='white')

ax.grid(
    axis='x',
    linestyle='--',
    alpha=0.15,
    color='white'
)

ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#444')
ax.spines['bottom'].set_color('#444')

plt.tight_layout()

st.pyplot(fig)

st.info(
    "For buyers, email type performance differs significantly. Welcome and unread-unused message scenarios should be prioritized for further testing."
)

# -------------------------
# Buyers vs Not Buyers Trend
# -------------------------

st.subheader("📈 Buyers vs Not Buyers: Daily Click Rate Trend")

buyer_trend = df.groupby(['date', 'buyer']).agg(
    delivered=('is_delivered', 'sum'),
    clicked=('is_clicked', 'sum')
).reset_index()

buyer_trend['click_rate_%'] = round(
    buyer_trend['clicked'] / buyer_trend['delivered'] * 100,
    2
)

trend_pivot = buyer_trend.pivot(
    index='date',
    columns='buyer',
    values='click_rate_%'
)

# beautiful line chart
fig, ax = plt.subplots(figsize=(10, 5))

fig.patch.set_facecolor('#0E1117')
ax.set_facecolor('#0E1117')

colors = {
    'Buyer': '#7C4DFF',
    'Not Buyer': '#00C2FF'
}

for column in trend_pivot.columns:
    ax.plot(
        trend_pivot.index,
        trend_pivot[column],
        marker='o',
        linewidth=2.5,
        label=column,
        color=colors.get(column)
    )

ax.set_title(
    'Daily Click Rate by Buyer Segment',
    fontsize=18,
    fontweight='bold',
    color='white',
    pad=20
)

ax.set_ylabel(
    'Click Rate',
    fontsize=11,
    color='white'
)

ax.tick_params(axis='x', colors='white')
ax.tick_params(axis='y', colors='white')

ax.grid(
    linestyle='--',
    alpha=0.15,
    color='white'
)

ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

ax.spines['left'].set_color('#444')
ax.spines['bottom'].set_color('#444')

legend = ax.legend(frameon=False)
for text in legend.get_texts():
    text.set_color('white')

plt.xticks(rotation=20)

plt.tight_layout()

st.pyplot(fig)

st.info(
    "Buyers consistently demonstrate higher click engagement compared to non-buyers, indicating stronger retention potential and higher responsiveness to email communication."
)

# -------------------------
# A/B Test Analysis
# -------------------------

st.subheader("🧪 A/B Test Analysis")

test_group = st.selectbox(
    "Select test group",
    [
        'group_1',
        'group_2',
        'group_3',
        'group_4'
    ]
)
# filter selected group

ab_df = df[
    df[test_group].notna()
].copy()

# -------------------------
# A/B metrics
# -------------------------

ab_analysis = ab_df.groupby(test_group).agg(
    users=('user_id', 'nunique'),
    delivered=('is_delivered', 'sum'),
    clicked=('is_clicked', 'sum'),
    total_credits=('total_credits', 'sum')
).reset_index()

ab_analysis['click_rate_%'] = round(
    ab_analysis['clicked'] /
    ab_analysis['delivered'] * 100,
    2
)

ab_analysis['avg_credits_per_user'] = round(
    ab_analysis['total_credits'] /
    ab_analysis['users'],
    2
)
# -------------------------
# A/B table
# -------------------------

ab_display = ab_analysis.copy()

ab_display.columns = [
    'Variant',
    'Users',
    'Delivered',
    'Clicked',
    'Total Credits',
    'Click Rate (%)',
    'Avg Credits per User'
]

with st.expander("View A/B test table"):

    st.dataframe(
        ab_display,
        use_container_width=True,
        hide_index=True
    )

# -------------------------
# Premium A/B comparison chart
# -------------------------

import matplotlib.pyplot as plt
import numpy as np

fig, ax1 = plt.subplots(figsize=(10, 5))

variants = ab_analysis[test_group]

x = np.arange(len(variants))
width = 0.32

# Colors
click_color = '#00C2FF'
credits_color = '#7C4DFF'

# Background
fig.patch.set_facecolor('#0E1117')
ax1.set_facecolor('#0E1117')

# CTR bars
bars1 = ax1.bar(
    x - width/2,
    ab_analysis['click_rate_%'],
    width,
    color=click_color,
    label='Click Rate'
)

# Second axis
ax2 = ax1.twinx()

# Credits bars
bars2 = ax2.bar(
    x + width/2,
    ab_analysis['avg_credits_per_user'],
    width,
    color=credits_color,
    label='Avg Credits per User'
)

# Title
ax1.set_title(
    f'A/B Test Performance — {test_group}',
    fontsize=18,
    fontweight='bold',
    color='white',
    pad=20
)

# X axis
ax1.set_xticks(x)
ax1.set_xticklabels(
    variants,
    fontsize=11,
    color='white',
    fontweight='bold'
)

# Axis labels
ax1.set_ylabel(
    'Click Rate',
    fontsize=11,
    color='white'
)

ax2.set_ylabel(
    'Avg Credits per User',
    fontsize=11,
    color='white'
)

# Tick colors
ax1.tick_params(axis='y', colors='white')
ax2.tick_params(axis='y', colors='white')

# Grid
ax1.grid(
    axis='y',
    linestyle='--',
    alpha=0.15,
    color='white'
)

# Remove borders
for spine in ['top', 'right']:
    ax1.spines[spine].set_visible(False)

ax2.spines['top'].set_visible(False)

ax1.spines['left'].set_color('#444')
ax1.spines['bottom'].set_color('#444')

# Value labels
for bar in bars1:
    height = bar.get_height()
    ax1.text(
        bar.get_x() + bar.get_width()/2,
        height + 0.08,
        f'{height:.2f}',
        ha='center',
        color='white',
        fontsize=10,
        fontweight='bold'
    )

for bar in bars2:
    height = bar.get_height()
    ax2.text(
        bar.get_x() + bar.get_width()/2,
        height + 2,
        f'{height:.1f}',
        ha='center',
        color='white',
        fontsize=10,
        fontweight='bold'
    )

# Custom legend
# Legend at bottom

legend = ax1.legend(
    handles=[bars1, bars2],
    labels=['Click Rate', 'Avg Credits/User'],
    loc='upper center',
    bbox_to_anchor=(0.5, -0.12),
    ncol=2,
    frameon=False,
    fontsize=10
)

for text in legend.get_texts():
    text.set_color('white')

plt.tight_layout()

st.pyplot(fig)

# -------------------------
# Statistical significance
# -------------------------

import math

control = ab_analysis[
    ab_analysis[test_group] == 'Control'
]

test = ab_analysis[
    ab_analysis[test_group] == 'Test'
]

control_clicks = int(control['clicked'].values[0])
test_clicks = int(test['clicked'].values[0])

control_delivered = int(control['delivered'].values[0])
test_delivered = int(test['delivered'].values[0])

# conversion rates

control_rate = control_clicks / control_delivered
test_rate = test_clicks / test_delivered

# pooled probability

pooled_rate = (
    control_clicks + test_clicks
) / (
    control_delivered + test_delivered
)

# standard error

standard_error = math.sqrt(
    pooled_rate * (1 - pooled_rate) *
    (
        (1 / control_delivered) +
        (1 / test_delivered)
    )
)

# z statistic

z_stat = (
    test_rate - control_rate
) / standard_error

# p-value

p_value = 2 * (
    1 - 0.5 * (
        1 + math.erf(
            abs(z_stat) / math.sqrt(2)
        )
    )
)

# -------------------------
# Display
# -------------------------

st.subheader("📊 Statistical Significance")

col1, col2 = st.columns(2)

col1.metric(
    "Z-statistic",
    round(z_stat, 3)
)

# beautiful p-value formatting

if p_value < 0.00001:
    p_text = "< 0.00001"
else:
    p_text = f"{p_value:.5f}"

col2.metric(
    "P-value",
    p_text
)

# -------------------------
# Interpretation
# -------------------------

alpha = 0.05

if p_value <= alpha:

    st.success(
        """
        P-value is below the significance threshold (0.05), 
        therefore the null hypothesis can be rejected.

        The observed difference between Control and Test groups 
        is statistically significant and is unlikely to be caused by random variation.
        """
    )

else:

    st.warning(
        """
        P-value is above the significance threshold (0.05), 
        therefore there is not enough evidence to reject the null hypothesis.

        The observed difference may be explained by random variation.
        """
    )

# -------------------------
# Experiment Uplift KPI Cards
# -------------------------

st.subheader("🚀 Experiment Uplift Overview")

control_ctr = control['click_rate_%'].values[0]
test_ctr = test['click_rate_%'].values[0]

control_credits = control['avg_credits_per_user'].values[0]
test_credits = test['avg_credits_per_user'].values[0]

ctr_uplift = round(
    ((test_ctr - control_ctr) / control_ctr) * 100,
    2
)

credits_uplift = round(
    ((test_credits - control_credits) / control_credits) * 100,
    2
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "CTR Uplift",
    f"{ctr_uplift}%",
    delta=f"{ctr_uplift}%"
)

col2.metric(
    "Credits/User Uplift",
    f"{credits_uplift}%",
    delta=f"{credits_uplift}%"
)

if p_value <= 0.05:
    confidence = "High"
else:
    confidence = "Low"

col3.metric(
    "Experiment Confidence",
    confidence
)

# -------------------------
# Experiment Decision Badge
# -------------------------

st.subheader("✅ Experiment Decision")

if p_value <= 0.05 and ctr_uplift > 0 and credits_uplift > 0:

    st.success(
        "🟢 Rollout Recommended: Test variant shows statistically significant improvement in engagement and monetization."
    )

elif ctr_uplift > 0 or credits_uplift > 0:

    st.warning(
        "🟡 Continue Testing: Test variant shows positive direction, but evidence is not strong enough for full rollout."
    )

else:

    st.error(
        "🔴 Do Not Roll Out: Test variant does not outperform Control on key metrics."
    )

# -------------------------
# Executive Summary
# -------------------------

st.subheader("🧠 Executive Summary")

st.info(
    f"""
    For the selected test group **{test_group}**, the Test variant shows a **{ctr_uplift}% uplift in click rate**
    and a **{credits_uplift}% uplift in average credits per user** compared to Control.

    Statistical testing shows **p-value {p_text}**, indicating that the observed difference is
    {"statistically significant" if p_value <= 0.05 else "not statistically significant"}.

    From a product perspective, this experiment should be evaluated primarily by click engagement and credits usage,
    because these metrics are closest to user return and monetization behavior.
    """
)


# -------------------------
# AI-generated recommendation
# -------------------------

st.subheader("🤖 AI-generated Recommendation & Summary")

control_ctr = control['click_rate_%'].values[0]
test_ctr = test['click_rate_%'].values[0]

control_credits = control['avg_credits_per_user'].values[0]
test_credits = test['avg_credits_per_user'].values[0]

ctr_uplift = round(
    ((test_ctr - control_ctr) / control_ctr) * 100,
    2
)

credits_uplift = round(
    ((test_credits - control_credits) / control_credits) * 100,
    2
)

# recommendation logic

if p_value <= 0.05 and ctr_uplift > 0:

    st.success(
        f"""
### Key Findings

- Test variant outperformed Control in click engagement metrics.
- Click Rate uplift: +{ctr_uplift}%
- Avg Credits per User uplift: +{credits_uplift}%
- Statistical significance was confirmed (p-value < 0.05).

### Product Interpretation

The experiment indicates that the tested email communication strategy drives stronger user engagement and downstream monetization behavior.

Buyers exposed to the Test variant demonstrate higher responsiveness and generate more post-click product activity compared to the Control group.

### Recommendation

Recommended action: scale the Test variant to a larger audience and validate long-term retention effects in future experiments.
        """
    )

elif ctr_uplift > 0:

    st.warning(
        f"""
### Key Findings

- Test variant shows positive directional uplift.
- Click Rate uplift: +{ctr_uplift}%
- Avg Credits per User uplift: +{credits_uplift}%

### Interpretation

Although the experiment demonstrates improvement trends, statistical significance was not reached.

### Recommendation

Continue the experiment with a larger sample size or longer duration before rollout decisions.
        """
    )

else:

    st.error(
        f"""
### Key Findings

- Test variant underperformed relative to Control.
- Click Rate uplift: {ctr_uplift}%
- Avg Credits per User uplift: {credits_uplift}%

### Interpretation

The current experiment does not provide evidence that the tested communication strategy improves engagement or monetization metrics.

### Recommendation

Revisit the experiment hypothesis, targeting logic, or email content before additional rollout attempts.
        """
    )