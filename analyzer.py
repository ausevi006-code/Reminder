
from typing import List, Dict, Optional
from datetime import datetime, date
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from io import BytesIO
import numpy as np


class DataAnalyzer:
    
    def __init__(self, db_handler):
        self.db = db_handler
    
    def get_weekly_summary(self, user_id: int) -> Dict:
        entries = self.db.get_entries_by_period(user_id, 7)
        
        if not entries:
            return {"error": "Нет данных за последнюю неделю"}
        
        total_entries = len(entries)
        avg_mood = sum(e['mood_score'] for e in entries) / total_entries
        avg_sleep = sum(e['sleep_hours'] for e in entries) / total_entries
        avg_work = sum(e['work_hours'] for e in entries) / total_entries
        
        best_day = max(entries, key=lambda x: x['mood_score'])
        worst_day = min(entries, key=lambda x: x['mood_score'])
        
        return {
            "period": "неделю",
            "total_days": total_entries,
            "avg_mood": round(avg_mood, 2),
            "avg_sleep": round(avg_sleep, 2),
            "avg_work": round(avg_work, 2),
            "best_day": best_day,
            "worst_day": worst_day
        }
    
    def get_monthly_summary(self, user_id: int) -> Dict:
        entries = self.db.get_entries_by_month(user_id)
        
        if not entries:
            return {"error": "Нет данных за текущий месяц"}
        
        total_entries = len(entries)
        avg_mood = sum(e['mood_score'] for e in entries) / total_entries
        avg_sleep = sum(e['sleep_hours'] for e in entries) / total_entries
        avg_work = sum(e['work_hours'] for e in entries) / total_entries
        
        best_day = max(entries, key=lambda x: x['mood_score'])
        worst_day = min(entries, key=lambda x: x['mood_score'])
        
        return {
            "period": "месяц",
            "total_days": total_entries,
            "avg_mood": round(avg_mood, 2),
            "avg_sleep": round(avg_sleep, 2),
            "avg_work": round(avg_work, 2),
            "best_day": best_day,
            "worst_day": worst_day
        }
    
    def generate_insights(self, user_id: int) -> str:
        entries = self.db.get_mood_correlation_with_sleep(user_id, 30)
        
        if len(entries) < 5:
            return "📊 Недостаточно данных для анализа. Продолжайте заполнять дневник!"
        
        insights = []
        
        good_sleep_days = [e for e in entries if e['sleep_hours'] >= 7]
        bad_sleep_days = [e for e in entries if e['sleep_hours'] < 7]
        
        if good_sleep_days and bad_sleep_days:
            avg_mood_good_sleep = sum(e['mood_score'] for e in good_sleep_days) / len(good_sleep_days)
            avg_mood_bad_sleep = sum(e['mood_score'] for e in bad_sleep_days) / len(bad_sleep_days)
            
            if avg_mood_good_sleep > avg_mood_bad_sleep + 0.5:
                insights.append(
                    f"😴 Вы лучше себя чувствуете после полноценного сна (7+ часов). "
                    f"Среднее настроение: {avg_mood_good_sleep:.1f} vs {avg_mood_bad_sleep:.1f}"
                )
        
        high_work_days = [e for e in entries if e['work_hours'] >= 8]
        low_work_days = [e for e in entries if e['work_hours'] < 8]
        
        if high_work_days and low_work_days:
            avg_mood_high_work = sum(e['mood_score'] for e in high_work_days) / len(high_work_days)
            avg_mood_low_work = sum(e['mood_score'] for e in low_work_days) / len(low_work_days)
            
            if avg_mood_high_work < avg_mood_low_work - 0.5:
                insights.append(
                    f"💼 Долгие рабочие дни (8+ часов) влияют на настроение. "
                    f"Среднее настроение: {avg_mood_high_work:.1f} vs {avg_mood_low_work:.1f}"
                )
        
        productive_good_mood = [e for e in entries if e['mood_score'] >= 4 and e['work_hours'] >= 6]
        if productive_good_mood:
            avg_sleep_prod = sum(e['sleep_hours'] for e in productive_good_mood) / len(productive_good_mood)
            insights.append(
                f"⭐ Ваши самые продуктивные дни с хорошим настроением "
                f"после {avg_sleep_prod:.1f} часов сна в среднем"
            )
        
        best_days = self.db.get_best_days(user_id, 30)
        if best_days:
            best_date_raw = best_days[0]['entry_date']
            if isinstance(best_date_raw, str):
                y, m, d = best_date_raw.split('-')
                best_date_str = f"{d}.{m}.{y}"
            else:
                best_date_str = best_date_raw.strftime('%d.%m.%Y')
                
            insights.append(f"🏆 Лучший день: {best_date_str} (настроение: {best_days[0]['mood_score']}/5)")
        
        if not insights:
            insights.append("📈 Продолжайте собирать данные для получения персональных инсайтов!")
        
        return "\n\n".join(insights)
    
    def create_mood_graph(self, user_id: int, days: int = 7) -> BytesIO:
        entries = self.db.get_entries_by_period(user_id, days)
        
        if not entries:
            return None
        
        entries.sort(key=lambda x: x['entry_date'])
        
        x_labels = []
        moods = []
        
        for e in entries:
            date_str = e['entry_date']
            if isinstance(date_str, str):
                try:
                    dt_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    x_labels.append(dt_obj.strftime('%d.%m'))
                    moods.append(e['mood_score'])
                except ValueError:
                    continue
            else:
                x_labels.append(date_str.strftime('%d.%m'))
                moods.append(e['mood_score'])

        if not x_labels:
            return None

        plt.figure(figsize=(10, 6))
        
        x_pos = range(len(x_labels))
        
        plt.plot(x_pos, moods, marker='o', linestyle='-', linewidth=2, markersize=8, color='#4CAF50', label='Настроение')
        plt.fill_between(x_pos, moods, alpha=0.2, color='#4CAF50')
        
        plt.title('Динамика настроения', fontsize=14, fontweight='bold')
        plt.xlabel('Дата', fontsize=12)
        plt.ylabel('Настроение (1-5)', fontsize=12)
        plt.ylim(0.5, 5.5)
        plt.yticks([1, 2, 3, 4, 5])
        plt.grid(True, alpha=0.3, axis='y')
        
        plt.xticks(x_pos, x_labels, rotation=45, ha='right')
        
        plt.tight_layout()
        
        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        
        return buf
    
    def create_correlation_graph(self, user_id: int) -> BytesIO:
        entries = self.db.get_mood_correlation_with_sleep(user_id, 30)
        
        if len(entries) < 3:
            return None
        
        sleep_hours = [e['sleep_hours'] for e in entries]
        mood_scores = [e['mood_score'] for e in entries]
        
        plt.figure(figsize=(10, 6))
        plt.scatter(sleep_hours, mood_scores, alpha=0.6, s=100, c='#2196F3', edgecolors='black')
        
        z = np.polyfit(sleep_hours, mood_scores, 1)
        p = np.poly1d(z)
        plt.plot(sleep_hours, p(sleep_hours), "r--", alpha=0.8, linewidth=2)
        
        plt.title('Влияние сна на настроение', fontsize=14, fontweight='bold')
        plt.xlabel('Часы сна', fontsize=12)
        plt.ylabel('Настроение (1-5)', fontsize=12)
        plt.xlim(3, 12)
        plt.ylim(0.5, 5.5)
        plt.yticks([1, 2, 3, 4, 5])
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        
        return buf
    
    def create_productivity_graph(self, user_id: int, days: int = 7) -> BytesIO:
        entries = self.db.get_entries_by_period(user_id, days)
        
        if not entries:
            return None
        
        entries.sort(key=lambda x: x['entry_date'])
        
        x_labels = []
        work_hours = []
        sleep_hours = []
        
        for e in entries:
            date_str = e['entry_date']
            if isinstance(date_str, str):
                try:
                    dt_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    x_labels.append(dt_obj.strftime('%d.%m'))
                    work_hours.append(e['work_hours'])
                    sleep_hours.append(e['sleep_hours'])
                except ValueError:
                    continue
            else:
                x_labels.append(date_str.strftime('%d.%m'))
                work_hours.append(e['work_hours'])
                sleep_hours.append(e['sleep_hours'])

        if not x_labels:
            return None

        x_pos = range(len(x_labels))

        fig, ax1 = plt.subplots(figsize=(10, 6))
        
        color1 = '#FF9800'
        color2 = '#9C27B0'
        
        bars1 = ax1.bar(x_pos, work_hours, width=0.4, color=color1, alpha=0.7, label='Работа/Учеба (ч)')
        ax1.set_xlabel('Дата', fontsize=12)
        ax1.set_ylabel('Рабочие часы', color=color1, fontsize=12)
        ax1.tick_params(axis='y', labelcolor=color1)
        ax1.set_ylim(0, max(work_hours) + 2 if work_hours else 12)
        

        ax2 = ax1.twinx()
        line2 = ax2.plot(x_pos, sleep_hours, color=color2, marker='o', linewidth=2, markersize=6, label='Сон (ч)')
        ax2.set_ylabel('Часы сна', color=color2, fontsize=12)
        ax2.tick_params(axis='y', labelcolor=color2)
        ax2.set_ylim(0, 12)
        
        plt.title('Продуктивность и сон', fontsize=14, fontweight='bold')
        
        ax1.set_xticks(x_pos)
        ax1.set_xticklabels(x_labels, rotation=45, ha='right')
        
        fig.legend(loc="upper right", bbox_to_anchor=(1,1), bbox_transform=ax1.transAxes)
        
        fig.tight_layout()
        
        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        
        return buf