import { type CSSProperties } from "react";
import { type DailyTotals, formatDay, money, wholeDollars } from "./report";

function axis(points: number[]) {
  const highest = Math.max(0, ...points);
  const lowest = Math.min(0, ...points);
  const step = Math.max(1, Math.ceil((highest - lowest) / 200) * 50);
  const top = Math.max(step, Math.ceil(highest / step) * step);
  const bottom = Math.floor(lowest / step) * step;
  const ticks = Array.from({ length: (top - bottom) / step + 1 }, (_, index) => top - index * step);
  return { top, bottom, ticks };
}

export function SpendChart({ days }: { days: DailyTotals[] }) {
  const values = days.flatMap(({ totals }) => [Number(totals.spend_usd), Number(totals.labor_value_usd)]);
  const { top, bottom, ticks } = axis(values);
  const scale = (value: number) => (value - bottom) / (top - bottom) * 100;
  const stride = Math.max(1, Math.ceil(days.length / 7));
  const hasTimings = days.some(({ totals }) => totals.timed_workflows > 0);

  return (
    <section className="panel chart-panel" aria-labelledby="trend-heading">
      <div className="panel-heading">
        <div><h2 id="trend-heading">Spend and labor value</h2><p>Daily totals in USD</p></div>
        <div className="legend"><span><i className="square spend" />Spend</span>{hasTimings ? <span><i className="square labor" />Modeled value</span> : null}</div>
      </div>
      {days.length === 0 ? <p className="chart-empty">No usage in the selected date range.</p> : (
        <div className="chart-scroll">
          <div className="chart" style={{ "--days": days.length, minWidth: Math.max(285, days.length * 28) } as CSSProperties}>
            <div className="chart-axis" aria-hidden="true">
              {ticks.map(tick => <span key={tick} style={{ bottom: `${scale(tick)}%` }}>{wholeDollars(tick)}</span>)}
            </div>
            <div className="chart-plot">
              {ticks.map(tick => <i key={tick} className="chart-rule" style={{ bottom: `${scale(tick)}%` }} />)}
              {days.map(({ day, totals }, index) => {
                const amounts = totals.timed_workflows
                  ? [Number(totals.spend_usd), Number(totals.labor_value_usd)]
                  : [Number(totals.spend_usd)];
                const labor = totals.timed_workflows ? money(totals.labor_value_usd) : "unavailable";
                return (
                  <div key={day} className="chart-day" role="img" aria-label={`${formatDay(day)}. Spend ${money(totals.spend_usd)}. Modeled value ${labor}.`}>
                    <div className="bars">
                      {amounts.map((amount, series) => <span
                        key={series}
                        title={`${formatDay(day)} · ${series === 0 ? "Spend" : "Modeled value"} ${money(amount)}`}
                        className={`bar ${series === 0 ? "spend" : "labor"}`}
                        style={{ bottom: `${scale(Math.min(amount, 0))}%`, height: `${Math.abs(amount) / (top - bottom) * 100}%` }}
                      />)}
                    </div>
                    {index % stride === 0 ? <span className="chart-label" aria-hidden="true">{formatDay(day)}</span> : null}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
