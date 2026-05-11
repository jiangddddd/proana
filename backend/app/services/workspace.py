from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import AIReport, Portfolio, User, UserPreference
from ..schemas import DashboardSelectedPortfolio, SettingGroup, SettingItem, SettingsSnapshot, TemplateCard, WorkspacePortfolioCard

TEMPLATE_CARDS = [
    TemplateCard(name="成长进攻模板", desc="适合偏成长、偏趋势、可接受较高波动的用户。", tag="高弹性"),
    TemplateCard(name="稳健底仓模板", desc="适合需要低波动和较高持有舒适度的用户。", tag="平衡"),
    TemplateCard(name="主题试错模板", desc="适合控制小仓位做主题观察与事件交易。", tag="实验"),
]


def ensure_user_preferences(db: Session, user: User) -> UserPreference:
    if user.preferences:
        return user.preferences

    preferences = UserPreference(user_id=user.id)
    db.add(preferences)
    db.flush()
    user.preferences = preferences
    return preferences


def build_settings_snapshot(preferences: UserPreference) -> SettingsSnapshot:
    report_focus = "、".join(preferences.report_focus or ["集中度", "回撤", "财报", "宏观数据"])
    inbox_status = "已开启" if preferences.notification_inbox_enabled else "已关闭"
    digest_status = "已开启" if preferences.notification_digest_enabled else "已关闭"
    return SettingsSnapshot(
        report_style=preferences.report_style,
        report_schedule=preferences.report_schedule,
        report_focus=list(preferences.report_focus or []),
        notification_inbox_enabled=preferences.notification_inbox_enabled,
        notification_risk_level=preferences.notification_risk_level,
        notification_digest_enabled=preferences.notification_digest_enabled,
        default_benchmarks=preferences.default_benchmarks,
        default_risk_profile=preferences.default_risk_profile,
        default_language=preferences.default_language,
        high_priority_rules=f"{preferences.notification_risk_level} / 日报生成 / 关键事件",
        groups=[
            SettingGroup(
                title="日报偏好",
                items=[
                    SettingItem(label="输出风格", value=preferences.report_style),
                    SettingItem(label="默认节奏", value=preferences.report_schedule),
                    SettingItem(label="重点关注", value=report_focus),
                ],
            ),
            SettingGroup(
                title="通知偏好",
                items=[
                    SettingItem(label="站内提醒", value=inbox_status),
                    SettingItem(label="高风险预警", value=preferences.notification_risk_level),
                    SettingItem(label="日报推送摘要", value=digest_status),
                ],
            ),
            SettingGroup(
                title="组合默认项",
                items=[
                    SettingItem(label="默认基准", value=preferences.default_benchmarks),
                    SettingItem(label="默认风险画像", value=preferences.default_risk_profile),
                    SettingItem(label="默认报告语言", value=preferences.default_language),
                ],
            ),
        ],
    )


def build_quick_insights(selected_portfolio: WorkspacePortfolioCard | None) -> list[str]:
    if not selected_portfolio:
        return [
            "先创建第一个组合，系统才会开始累计日报和风险体检。",
            "组合层洞察会比单票涨跌更能帮助你稳定复盘节奏。",
            "日报不是提醒你频繁交易，而是帮助你理解账户真正的变化来源。",
        ]

    return [
        selected_portfolio.one_line,
        f"当前最需要优先处理的是 {selected_portfolio.risk_label} 风险，评分 {selected_portfolio.risk} / 100。",
        f"{selected_portfolio.name} 目前阶段回撤 {selected_portfolio.drawdown:.2f}%，更适合先看结构再决定动作。",
    ]


def build_workspace_portfolio_card(
    portfolio: Portfolio,
    analysis: dict,
    latest_report: AIReport | None,
) -> WorkspacePortfolioCard:
    metrics = analysis["metrics"]
    return WorkspacePortfolioCard(
        id=portfolio.id,
        name=portfolio.name,
        tag=portfolio.tag or portfolio.portfolio_type or portfolio.risk_preference,
        benchmark=portfolio.benchmark,
        target_market=portfolio.target_market,
        financing_liability=portfolio.financing_liability,
        value=metrics.total_market_value,
        daily_pnl=metrics.daily_pnl,
        daily_pct=round(metrics.daily_return * 100, 2),
        total_pct=round(metrics.total_return * 100, 2),
        total_pnl=metrics.total_pnl,
        drawdown=analysis["drawdown"],
        risk=metrics.risk_score,
        risk_label=metrics.risk_label,
        summary=analysis["summary"],
        one_line=analysis["one_line"],
        latest_report_id=latest_report.id if latest_report else None,
        latest_report_headline=latest_report.headline if latest_report else None,
    )


def build_dashboard_selected_portfolio(
    portfolio: Portfolio,
    analysis: dict,
    latest_report: AIReport | None,
) -> DashboardSelectedPortfolio:
    card = build_workspace_portfolio_card(portfolio, analysis, latest_report)
    return DashboardSelectedPortfolio(
        **card.model_dump(),
        performance_data=analysis["performance_data"],
        watch_items=analysis["watch_items"],
    )
