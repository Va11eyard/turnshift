import { CartesianGrid, Line, LineChart, ReferenceLine, XAxis, YAxis } from "recharts"
import { ChartContainer, type ChartConfig } from "@/components/ui/chart"
import { cn } from "@/lib/utils"

const chartConfig = {
  score: { label: "CUSUM score", color: "var(--primary)" },
} satisfies ChartConfig

type CusumChartProps = {
  /** Score per turn, in order. */
  scores: number[]
  /** Alarm line (the paper's threshold for this corpus). */
  threshold: number
  /** How many turns to draw; the rest of the axis stays empty. Defaults to all. */
  revealed?: number
  /** 1-based turn at which the author changes, if any. */
  changeTurn?: number | null
  /** 1-based turn of the first alarm, if any. */
  alarmTurn?: number | null
  className?: string
}

/** CUSUM score per turn against a fixed alarm line. Used by the hero and the demo. */
export function CusumChart({
  scores,
  threshold,
  revealed = scores.length,
  changeTurn = null,
  alarmTurn = null,
  className,
}: CusumChartProps) {
  const data = scores.map((score, index) => ({
    turn: index + 1,
    score: index < revealed ? score : null,
  }))
  const top = Math.ceil(Math.max(threshold * 1.2, ...scores))
  const changeShown = changeTurn !== null && revealed >= changeTurn
  const alarmShown = alarmTurn !== null && revealed >= alarmTurn

  return (
    <ChartContainer config={chartConfig} className={cn("w-full", className)}>
      <LineChart data={data} margin={{ left: 0, right: 12, top: 12, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" vertical={false} />
        <XAxis
          dataKey="turn"
          type="number"
          domain={[1, scores.length]}
          allowDecimals={false}
          tickLine={false}
          axisLine={false}
          tickMargin={8}
          ticks={scores.map((_, index) => index + 1).filter((turn) => turn % 2 === 1)}
          interval={0}
        />
        <YAxis
          domain={[0, top]}
          width={28}
          tickLine={false}
          axisLine={false}
          allowDecimals={false}
        />
        <ReferenceLine
          y={threshold}
          stroke="var(--destructive)"
          strokeDasharray="4 4"
          label={{
            value: "alarm line",
            position: "insideTopLeft",
            fill: "var(--muted-foreground)",
            fontSize: 12,
          }}
        />
        {changeShown && (
          <ReferenceLine
            x={changeTurn}
            stroke="var(--muted-foreground)"
            strokeDasharray="2 4"
            label={{
              value: "author changes",
              position: "insideTopLeft",
              fill: "var(--muted-foreground)",
              fontSize: 12,
            }}
          />
        )}
        <Line
          type="linear"
          dataKey="score"
          stroke="var(--color-score)"
          strokeWidth={2.5}
          isAnimationActive={false}
          connectNulls={false}
          dot={(props: { cx?: number; cy?: number; index?: number; payload?: { score: number | null } }) => {
            const key = `dot-${props.index}`
            if (props.payload?.score == null || props.cx == null || props.cy == null) {
              return <g key={key} />
            }
            const isAlarm = alarmShown && props.index === (alarmTurn as number) - 1
            return isAlarm ? (
              <circle key={key} cx={props.cx} cy={props.cy} r={6} fill="var(--destructive)" />
            ) : (
              <circle key={key} cx={props.cx} cy={props.cy} r={2.5} fill="var(--color-score)" />
            )
          }}
        />
      </LineChart>
    </ChartContainer>
  )
}
