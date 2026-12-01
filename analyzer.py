from typing import List, Dict
from datetime import datetime
from io import BytesIO
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


class DataAnalyzer:
    def __init__(self, db_handler):
        self.db = db_handler

    def get_weekly_summary(self, user_id: int) -> Dict:
        entries = self.db.get_entries_by_period(user_id, 7)
        if not entries:
            return {"error": "Нет данных за последнюю неделю"}
        return self._make_summary(entries, "неделю")

    def get_monthly_summary(self, user_id: int) -> Dict:
        entries = self.db.get_entries_by_month(user_id)
        if not entries:
            return {"error": "Нет данных за текущий месяц"}
        return self._make_summary(entries, "месяц")

    @staticmethod
    def _make_summary(entries: List[Dict], period: str) -> Dict:
        total = len(entries)
        return {
            "period": period,
            "total_days": total,
            "avg_mood": round(sum(e['mood_score'] for e in entries) / total, 2),
            "avg_sleep": round(sum(e['sleep_hours'] for e in entries) / total, 2),
            "avg_work": round(sum(e['work_hours'] for e in entries) / total, 2),
            "best_day": max(entries, key=lambda x: x['mood_score']),
            "worst_day": min(entries, key=lambda x: x['mood_score']),
        }

    def generate_insights(self, user_id: int) -> str:
        entries = self.db.get_mood_correlation_with_sleep(user_id, 30)
        if len(entries) < 5:
            return "📊 Недостаточно данных для анализа. Продолжайте заполнять дневник!"

        insights = []
        good_sleep = [e for e in entries if e['sleep_hours'] >= 7]
        bad_sleep = [e for e in entries if e['sleep_hours'] < 7]
        if good_sleep and bad_sleep:
            good_avg = sum(e['mood_score'] for e in good_sleep) / len(good_sleep)
            bad_avg = sum(e['mood_score'] for e in bad_sleep) / len(bad_sleep)
            if good_avg > bad_avg + 0.5:
                insights.append(f"😴 Вы лучше себя чувствуете после полноценного сна (7+ часов). Среднее настроение: {good_avg:.1f} vs {bad_avg:.1f}")

        high_work = [e for e in entries if e['work_hours'] >= 8]
        low_work = [e for e in entries if e['work_hours'] < 8]
        if high_work and low_work:
            high_avg = sum(e['mood_score'] for e in high_work) / len(high_work)
            low_avg = sum(e['mood_score'] for e in low_work) / len(low_work)
            if high_avg < low_avg - 0.5:
                insights.append(f"💼 Долгие рабочие дни (8+ часов) влияют на настроение. Среднее настроение: {high_avg:.1f} vs {low_avg:.1f}")

        productive = [e for e in entries if e['mood_score'] >= 4 and e['work_hours'] >= 6]
        if productive:
            avg_sleep = sum(e['sleep_hours'] for e in productive) / len(productive)
            insights.append(f"⭐ Ваши самые продуктивные дни с хорошим настроением после {avg_sleep:.1f} часов сна в среднем")

        best_days = self.db.get_best_days(user_id, 30)
        if best_days:
            raw = best_days[0]['entry_date']
            if isinstance(raw, str):
                y, m, d = raw.split('-')
                date_str = f"{d}.{m}.{y}"
            else:
                date_str = raw.strftime('%d.%m.%Y')
            insights.append(f"🏆 Лучший день: {date_str} (настроение: {best_days[0]['mood_score']}/5)")

        return "\n\n".join(insights or ["📈 Продолжайте собирать данные для получения персональных инсайтов!"])

    def create_mood_graph(self, user_id: int, days: int = 7):
        entries = self.db.get_entries_by_period(user_id, days)
        if not entries:
            return None
        entries.sort(key=lambda x: str(x['entry_date']))
        labels, moods = [], []
        for entry in entries:
            raw = entry['entry_date']
            try:
                dt = datetime.strptime(str(raw), '%Y-%m-%d')
                labels.append(dt.strftime('%d.%m'))
                moods.append(entry['mood_score'])
            except ValueError:
                continue
        if not labels:
            return None
        fig, ax = plt.subplots(figsize=(10, 6))
        x = range(len(labels))
        ax.plot(x, moods, marker='o', linewidth=2, markersize=8, color='#4CAF50')
        ax.fill_between(x, moods, alpha=0.2, color='#4CAF50')
        ax.set_title('Динамика настроения', fontsize=14, fontweight='bold')
        ax.set_ylim(0.5, 5.5)
        ax.set_yticks([1, 2, 3, 4, 5])
        ax.set_xticks(list(x), labels, rotation=45, ha='right')
        ax.grid(True, alpha=0.3, axis='y')
        fig.tight_layout()
        return self._save_and_close(fig)

    def create_correlation_graph(self, user_id: int):
        entries = self.db.get_mood_correlation_with_sleep(user_id, 30)
        if len(entries) < 3:
            return None
        sleep = [e['sleep_hours'] for e in entries]
        moods = [e['mood_score'] for e in entries]
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.scatter(sleep, moods, alpha=0.6, s=100, c='#2196F3', edgecolors='black')
        if len(set(sleep)) > 1:
            z = np.polyfit(sleep, moods, 1)
            ax.plot(sorted(sleep), np.poly1d(z)(sorted(sleep)), "r--", alpha=0.8, linewidth=2)
        ax.set_title('Влияние сна на настроение', fontsize=14, fontweight='bold')
        ax.set_xlabel('Часы сна')
        ax.set_ylabel('Настроение (1-5)')
        ax.set_xlim(0, 24)
        ax.set_ylim(0.5, 5.5)
        ax.set_yticks([1, 2, 3, 4, 5])
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return self._save_and_close(fig)

    def create_productivity_graph(self, user_id: int, days: int = 7):
        entries = self.db.get_entries_by_period(user_id, days)
        if not entries:
            return None
        entries.sort(key=lambda x: str(x['entry_date']))
        labels, work, sleep = [], [], []
        for entry in entries:
            try:
                dt = datetime.strptime(str(entry['entry_date']), '%Y-%m-%d')
                labels.append(dt.strftime('%d.%m'))
                work.append(entry['work_hours'])
                sleep.append(entry['sleep_hours'])
            except ValueError:
                continue
        if not labels:
            return None
        fig, ax1 = plt.subplots(figsize=(10, 6))
        x = range(len(labels))
        ax1.bar(x, work, width=0.4, color='#FF9800', alpha=0.7, label='Работа/Учеба (ч)')
        ax1.set_ylim(0, max(max(work, default=0) + 2, 12))
        ax2 = ax1.twinx()
        ax2.plot(x, sleep, color='#9C27B0', marker='o', linewidth=2, label='Сон (ч)')
        ax2.set_ylim(0, 24)
        ax1.set_xticks(list(x), labels, rotation=45, ha='right')
        ax1.set_title('Продуктивность и сон', fontsize=14, fontweight='bold')
        fig.legend(loc='upper right')
        fig.tight_layout()
        return self._save_and_close(fig)

    @staticmethod
    def _save_and_close(fig) -> BytesIO:
        buf = BytesIO()
        fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close(fig)
        return buf
