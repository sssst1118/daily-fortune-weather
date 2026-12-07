#!/usr/bin/env python3
"""
风水每日运道 + 天气预报 — 每日自动推送系统
============================================
集成: cnlunar(黄历) + 和风天气 + 微信推送 + 邮件推送
通过 GitHub Actions 每日定时运行，零成本部署

使用方法:
    1. cp .env.example .env  并填入真实配置
    2. pip install -r requirements.txt
    3. python main.py
"""

import os
import sys
import io
from datetime import datetime

# 修复 Windows 控制台 UTF-8 编码问题
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

from dotenv import load_dotenv

from providers.lunar_calendar import get_lunar_data, get_fortune_summary
from providers.weather import get_weather
from templates.formatter import (
    format_wechat_data,
    format_email_html,
    format_console_output,
)
from notifiers.wechat import send_wechat_message
from notifiers.email_notifier import send_email


def main():
    # --- 加载配置 ---
    load_dotenv()

    # 天气配置
    qweather_key = os.getenv("QWEATHER_API_KEY", "")
    city_id = os.getenv("CITY_LOCATION_ID", "101010100")
    city_name = os.getenv("CITY_NAME", "北京")

    # 微信配置
    wechat_app_id = os.getenv("WECHAT_APP_ID", "")
    wechat_app_secret = os.getenv("WECHAT_APP_SECRET", "")
    wechat_open_id = os.getenv("WECHAT_OPEN_ID", "")
    wechat_template_id = os.getenv("WECHAT_TEMPLATE_ID", "")

    # 邮件配置
    # email_enabled = os.getenv("EMAIL_ENABLED", "true").lower() == "true"
    # email_host = os.getenv("EMAIL_SMTP_HOST", "smtp.qq.com")
    # email_port = int(os.getenv("EMAIL_SMTP_PORT", "587"))
    # email_sender = os.getenv("EMAIL_SENDER", "")
    # email_password = os.getenv("EMAIL_PASSWORD", "")
    # email_receiver = os.getenv("EMAIL_RECEIVER", "")

    # 推送开关
    push_wechat = os.getenv("PUSH_WECHAT", "true").lower() == "true"
    push_email = os.getenv("PUSH_EMAIL", "true").lower() == "true"

    print("=" * 50)
    print("  ☯️  风水每日运道 · 天气预报")
    print(f"  运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    # --- Step 1: 获取黄历数据 ---
    print("\n[1/4] 📿 获取黄历数据...")
    try:
        lunar_data = get_lunar_data()
        fortune = get_fortune_summary(lunar_data)
        print(f"  农历: {lunar_data['lunar_full']}")
        print(f"  宜忌等第: {lunar_data['level']}")
        print(f"  建除: {lunar_data['day_officer']} | 星宿: {lunar_data['stars_28']}")
    except Exception as e:
        print(f"  ❌ 黄历数据获取失败: {e}")
        sys.exit(1)

    # --- Step 2: 获取天气数据 ---
    print("\n[2/4] 🌤️  获取天气数据...")
    weather_data = {}
    if qweather_key and qweather_key != "your_qweather_api_key_here":
        try:
            weather_data = get_weather(qweather_key, city_id, city_name)
            now = weather_data.get("now", {})
            print(f"  城市: {city_name}")
            print(f"  天气: {now.get('text', '--')} | 温度: {now.get('temp', '--')}°C")
            print(f"  AQI: {weather_data.get('air', {}).get('aqi', '--')}")
        except Exception as e:
            print(f"  ⚠️ 天气数据获取失败: {e}，将继续推送（不含天气）")
    else:
        print("  ⚠️ 未配置和风天气 API Key，跳过天气数据")

    # --- Step 3: 格式化消息 ---
    print("\n[3/4] 📝 生成推送内容...")
    wechat_msg = format_wechat_data(lunar_data, fortune, weather_data)
    email_html = format_email_html(lunar_data, fortune, weather_data)
    console_output = format_console_output(lunar_data, fortune, weather_data)
    print("  内容生成完成 ✓")

    # --- Step 4: 推送 ---
    print("\n[4/4] 🚀 执行推送...")
    success_count = 0

    # 微信推送
    if push_wechat:
        print("  → 微信推送...")
        if send_wechat_message(
            wechat_app_id, wechat_app_secret,
            wechat_open_id, wechat_template_id, wechat_msg,
        ):
            success_count += 1

    # 邮件推送
    if push_email and email_enabled:
        print("  → 邮件推送...")
        subject = f"☯️ {lunar_data['lunar_month']}{lunar_data['lunar_day']} · 风水每日运道"
        if send_email(
            email_host, email_port,
            email_sender, email_password, email_receiver,
            subject, email_html,
        ):
            success_count += 1

    # --- 结果 ---
    print("\n" + "=" * 50)
    if success_count > 0:
        print(f"  ✅ 推送完成! 成功 {success_count} 个渠道")
    else:
        print(f"  ⚠️ 未成功推送任何渠道，请检查配置")
    print("=" * 50)

    # 打印终端输出 (用于 GitHub Actions 日志)
    print(f"\n{console_output}")


if __name__ == "__main__":
    main()
