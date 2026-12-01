import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
from io import BytesIO

class DataAnalyzer:
    def __init__(self, db_handler):
        self.db = db_handler

    def get_weekly_summary(self, user_id: int):
        return self._summary(self.db.get_entries_by_period(user_id, 7), 'неделю', 'Нет данных за последнюю неделю')

    def get_monthly_summary(self, user_id: int):
        return self._summary(self.db.get_entries_by_month(user_id), 'месяц', 'Нет данных за текущий месяц')

    @staticmethod
    def _summary(entries, period, empty_message):
        if not entries:
            return {'error': empty_message}
        count = len(entries)
        return {
            'period': period, 'total_days': count,
            'avg_mood': round(sum(x['mood_score'] for x in entries) / count, 2),
            'avg_sleep': round(sum(x['sleep_hours'] for x in entries) / count, 2),
            'avg_work': round(sum(x['work_hours'] for x in entries) / count, 2),
            'best_day': max(entries, key=lambda x: x['mood_score']),
            'worst_day': min(entries, key=lambda x: x['mood_score']),
        }

    def generate_insights(self, user_id: int) -> str:
        entries = self.db.get_mood_correlation_with_sleep(user_id, 30)
        if len(entries) < 5:
            return '📊 Недостаточно данных для анализа. Продолжайте заполнять дневник!'
        insights = []
        good = [e for e in entries if e['sleep_hours'] >= 7]
        short = [e for e in entries if e['sleep_hours'] < 7]
        if good and short:
            a = sum(e['mood_score'] for e in good) / len(good)
            b = sum(e['mood_score'] for e in short) / len(short)
            if a > b + .5:
                insights.append(f'😴 После 7+ часов сна среднее настроение выше: {a:.1f} против {b:.1f}')
        long_work = [e for e in entries if e['work_hours'] >= 8]
        short_work = [e for e in entries if e['work_hours'] < 8]
        if long_work and short_work:
            a = sum(e['mood_score'] for e in long_work) / len(long_work)
            b = sum(e['mood_score'] for e in short_work) / len(short_work)
            if a < b - .5:
                insights.append(f'💼 В дни с 8+ часами работы среднее настроение ниже: {a:.1f} против {b:.1f}')
        productive = [e for e in entries if e['mood_score'] >= 4 and e['work_hours'] >= 6]
        if productive:
            avg_sleep = sum(e['sleep_hours'] for e in productive) / len(productive)
            insights.append(f'⭐ В продуктивные дни вы спали в среднем {avg_sleep:.1f} ч')
        best = self.db.get_best_days(user_id, 30)
        if best:
            raw = str(best[0]['entry_date'])
            try:
                formatted = datetime.strptime(raw, '%Y-%m-%d').strftime('%d.%m.%Y')
            except ValueError:
                formatted = raw
            insights.append(f"🏆 Лучший день: {formatted} (настроение: {best[0]['mood_score']}/5)")
        return '\n\n'.join(insights or ['📈 Продолжайте собирать данные для персональных инсайтов!'])

    def create_mood_graph(self, user_id: int, days: int = 7):
        entries = self.db.get_entries_by_period(user_id, days)
        if not entries:
            return None
        entries.sort(key=lambda e: str(e['entry_date']))
        dates, moods = self._date_labels(entries, 'mood_score')
        if not dates:
            return None
        fig, ax = plt.subplots(figsize=(10, 6))
        x = range(len(dates))
        ax.plot(x, moods, marker='o', color='#4CAF50')
        ax.fill_between(x, moods, alpha=.2, color='#4CAF50')
        ax.set(title='Динамика настроения', ylim=(.5, 5.5))
        ax.set_yticks([1, 2, 3, 4, 5])
        ax.set_xticks(list(x), dates, rotation=45, ha='right')
        ax.grid(True, alpha=.3, axis='y')
        fig.tight_layout()
        return self._save(fig)

    def create_correlation_graph(self, user_id: int):
        entries = self.db.get_mood_correlation_with_sleep(user_id, 30)
        if len(entries) < 3:
            return None
        sleep = [e['sleep_hours'] for e in entries]
        moods = [e['mood_score'] for e in entries]
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.scatter(sleep, moods, alpha=.6, s=100, c='#2196F3', edgecolors='black')
        if len(set(sleep)) > 1:
            ordered = sorted(sleep)
            coeff = np.polyfit(sleep, moods, 1)
            ax.plot(ordered, np.poly1d(coeff)(ordered), 'r--')
        ax.set(title='Влияние сна на настроение', xlabel='Часы сна', ylabel='Настроение (1-5)', ylim=(.5, 5.5))
        ax.set_yticks([1, 2, 3, 4, 5])
        ax.grid(True, alpha=.3)
        fig.tight_layout()
        return self._save(fig)

    def create_productivity_graph(self, user_id: int, days: int = 7):
        entries = self.db.get_entries_by_period(user_id, days)
        if not entries:
            return None
        entries.sort(key=lambda e: str(e['entry_date']))
        labels, work = self._date_labels(entries, 'work_hours')
        _, sleep = self._date_labels(entries, 'sleep_hours')
        if not labels:
            return None
        fig, ax1 = plt.subplots(figsize=(10, 6))
        x = range(len(labels))
        ax1.bar(x, work, width=.4, color='#FF9800', label='Работа (ч)')
        ax1.set_ylim(0, max(12, max(work) + 2))
        ax1.set_xticks(list(x), labels, rotation=45, ha='right')
        ax2 = ax1.twinx()
        ax2.plot(x, sleep, color='#9C27B0', marker='o', label='Сон (ч)')
        ax2.set_ylim(0, 24)
        ax1.set_title('Продуктивность и сон')
        fig.tight_layout()
        return self._save(fig)

    @staticmethod
    def _date_labels(entries, key):
        labels, values = [], []
        for entry in entries:
            try:
                dt = datetime.strptime(str(entry['entry_date']), '%Y-%m-%d')
            except ValueError:
                continue
            labels.append(dt.strftime('%d.%m'))
            values.append(entry[key])
        return labels, values

    @staticmethod
    def _save(fig) -> BytesIO:
        buffer = BytesIO()
        fig.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
        buffer.seek(0)
        plt.close(fig)
        return buffer
