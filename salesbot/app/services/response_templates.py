"""f-string response templates for SalesBot chat intents."""


def _date_suffix(date_filter: str | None) -> str:
    return f" (filtered to: {date_filter})" if date_filter else ""


def render_sales_summary(data: dict) -> str:
    if data.get("status") == "no_data":
        return f"No sales data found{_date_suffix(data.get('date_filter'))}. Please upload a dataset first."
    s = _date_suffix(data.get("date_filter"))
    return (
        f"**Sales Summary{s}**\n\n"
        f"Total Revenue: **₹{data['total_revenue']:,.2f}**\n"
        f"Units Sold: **{data['total_units_sold']:,}**\n"
        f"Orders: **{data['order_count']:,}**\n"
        f"Avg Order Value: **₹{data['avg_order_value']:,.2f}**\n"
        f"Products: **{data['product_count']}**\n"
        f"Avg Profit Ratio: **{data['avg_profit_ratio']:.1%}**"
    )


def render_top_products_revenue(data: dict) -> str:
    if data.get("status") == "no_data":
        return f"No sales data found{_date_suffix(data.get('date_filter'))}."
    s = _date_suffix(data.get("date_filter"))
    lines = [f"**Top Products by Revenue{s}**\n"]
    for i, p in enumerate(data["products"], 1):
        lines.append(
            f"{i}. **{p['product_name']}** — ₹{p['total_revenue']:,.2f} "
            f"({p['revenue_share']}% share | {p['total_qty']:,} units)"
        )
    return "\n".join(lines)


def render_top_products_volume(data: dict) -> str:
    if data.get("status") == "no_data":
        return f"No sales data found{_date_suffix(data.get('date_filter'))}."
    s = _date_suffix(data.get("date_filter"))
    lines = [f"**Top Products by Volume{s}**\n"]
    for i, p in enumerate(data["products"], 1):
        lines.append(
            f"{i}. **{p['product_name']}** — {p['total_qty']:,} units "
            f"(₹{p['total_revenue']:,.2f} revenue)"
        )
    return "\n".join(lines)


def render_revenue_trend(data: dict) -> str:
    if data.get("status") == "no_data":
        return "No sales data found. Please upload a dataset first."
    if data.get("status") == "insufficient_data":
        return "Need at least 2 months of data to show a trend."
    direction = data["trend_direction"]
    change    = abs(data["overall_change"])
    arrow     = "↑" if direction == "growing" else "↓"
    lines = [f"**Revenue Trend** ({data['first_month']} → {data['last_month']})\n"]
    lines.append(f"Revenue is **{direction}** {arrow} {change}% overall.\n")
    lines.append("**Monthly breakdown (last 6 months):**")
    for m in data["monthly"][-6:]:
        mom = (
            f" ({'+' if (m['mom_change'] or 0) >= 0 else ''}{m['mom_change']}% MoM)"
            if m["mom_change"] is not None else ""
        )
        lines.append(f"  {m['month']} — ₹{m['revenue']:,.0f}{mom}")
    return "\n".join(lines)


def render_top_customers(data: dict) -> str:
    if data.get("status") == "no_data":
        return f"No customer data found{_date_suffix(data.get('date_filter'))}."
    s = _date_suffix(data.get("date_filter"))
    lines = [f"**Top Customer Segments by Spend{s}**\n"]
    for i, c in enumerate(data["segments"], 1):
        lines.append(
            f"{i}. **{c['segment']}** — ₹{c['total_spend']:,.2f} "
            f"({c['share_pct']}% | {c['orders']:,} orders)"
        )
    return "\n".join(lines)


def render_sales_velocity(data: dict) -> str:
    if data.get("status") == "no_data":
        return "No sales data found to compute velocity."
    lines = [f"**Sales Velocity** (median: {data['median_velocity']} units/month)\n"]
    fast = data.get("fast_movers", [])
    if fast:
        lines.append("**Fast Movers:**")
        for p in fast:
            lines.append(f"  • {p['product_name']} — {p['velocity_per_month']} units/month")
    slow = data.get("slow_movers", [])
    if slow:
        lines.append("\n**Slow Movers:**")
        for p in slow:
            lines.append(f"  • {p['product_name']} — {p['velocity_per_month']} units/month")
    return "\n".join(lines)


def render_seasonal_patterns(data: dict) -> str:
    if data.get("status") == "no_data":
        return "No sales data found for seasonal analysis."
    lines = [
        "**Seasonal Sales Patterns**\n",
        f"Best quarter: **{data['best_quarter']}** — ₹{data['best_quarter_revenue']:,.2f}",
        f"Weakest quarter: **{data['worst_quarter']}** — ₹{data['worst_quarter_revenue']:,.2f}\n",
        "**Quarterly breakdown:**",
    ]
    for q in data["quarterly"]:
        lines.append(f"  {q['quarter']} — ₹{q['revenue']:,.2f}")
    return "\n".join(lines)


def render_strategy_suggestions(data: dict) -> str:
    if data.get("status") in ("no_data", "no_model"):
        return data.get("message", "No strategy data available. Train the model first.")
    lines = [f"**Marketing Strategy Recommendations** ({data['total_products']} products analysed)\n"]
    for s in data["strategies"][:8]:
        rec   = s.get("recommendation", "—")
        score = s.get("promotion_score", 0)
        growth = s.get("demand_growth", 0)
        lines.append(
            f"**{s['rank']}. {s['product_name']}** [{rec}] — score: {score}\n"
            f"   Forecast 90d qty: {s.get('total_predicted_qty', '—')} | "
            f"Demand growth: {'+' if growth >= 0 else ''}{growth}% | "
            f"Profit ratio: {s.get('avg_profit_ratio', '—')}"
        )
    return "\n\n".join(lines)


def render_unknown() -> str:
    return (
        "I can help you with:\n\n"
        "• **Sales summary** — 'Give me a sales overview'\n"
        "• **Top products by revenue** — 'Which product made the most money?'\n"
        "• **Top products by volume** — 'What are the most sold products?'\n"
        "• **Revenue trend** — 'Show me monthly sales trend'\n"
        "• **Customer segments** — 'Which customer segment spends most?'\n"
        "• **Sales velocity** — 'Which products are slow moving?'\n"
        "• **Seasonal patterns** — 'What is our best quarter?'\n"
        "• **Strategy** — 'What should we promote this month?'\n\n"
        "You can filter by time: 'top products in Q1 2026' or 'revenue in March'."
    )
