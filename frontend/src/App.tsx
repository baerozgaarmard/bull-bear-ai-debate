import { useState } from 'react'
import { motion } from 'motion/react'
import SplitText from './components/SplitText'
import { Bar } from './components/charts/bar'
import { BarChart } from './components/charts/bar-chart'
import { BarXAxis } from './components/charts/bar-x-axis'
import { Grid } from './components/charts/grid'
import { Line, LineChart } from './components/charts/line-chart'
import { ChartTooltip } from './components/charts/tooltip/chart-tooltip'
import { XAxis } from './components/charts/x-axis'

type Excerpt = { text: string; form: string; filing_date: string; accession: string }
type Filing = { accession: string; form: string; filing_date: string; primary_doc: string }
type Debate = {
  ticker: string
  cik: number
  turns: { role: string; text: string }[]
  verdict: {
    bull: Record<string, number>
    bear: Record<string, number>
    winner: 'bull' | 'bear'
    reasons: string
  }
  rubric: Record<string, string>
  excerpts: Excerpt[]
  filings: Filing[]
  price_history: { source: string; points: { date: string; close: number }[] }
  llm_provider: string
}

const RUBRIC_KEYS = ['evidence_quality', 'filing_grounding', 'logic'] as const

export default function App() {
  const [ticker, setTicker] = useState('AAPL')
  const [status, setStatus] = useState<'idle' | 'running' | 'done' | 'error'>('idle')
  const [error, setError] = useState('')
  const [debate, setDebate] = useState<Debate | null>(null)

  async function runDebate() {
    const t = ticker.trim().toUpperCase()
    if (!/^[A-Z]{1,5}$/.test(t)) {
      setError('Enter a 1–5 letter ticker symbol.')
      setStatus('error')
      return
    }
    setStatus('running')
    setError('')
    setDebate(null)
    try {
      const res = await fetch('/api/debate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker: t }),
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || `Debate failed (${res.status})`)
      }
      setDebate(await res.json())
      setStatus('done')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Debate failed.')
      setStatus('error')
    }
  }

  const scoreData = debate
    ? RUBRIC_KEYS.map((k) => ({
        name: k.replace('_', ' '),
        bull: debate.verdict.bull[k],
        bear: debate.verdict.bear[k],
      }))
    : []

  const lastClose = debate?.price_history.points.at(-1)
  const winnerTotal = debate ? debate.verdict[debate.verdict.winner].total : 0
  const loserTotal = debate
    ? debate.verdict[debate.verdict.winner === 'bull' ? 'bear' : 'bull'].total
    : 0

  return (
    <div className="mx-auto max-w-5xl px-4 py-10">
      <header className="text-center">
        <SplitText
          text="BULL vs BEAR"
          className="text-5xl font-black tracking-tight"
          splitType="chars"
          delay={40}
          duration={0.6}
        />
        <p className="mt-3 text-stone-500">
          Two AI agents debate a stock using its real SEC filings. A third agent judges.
        </p>
      </header>

      <form
        className="mt-8 flex justify-center gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          runDebate()
        }}
      >
        <input
          value={ticker}
          onChange={(e) => setTicker(e.target.value.toUpperCase())}
          placeholder="AAPL"
          maxLength={5}
          aria-label="Ticker symbol"
          className="w-28 rounded-md border border-stone-300 bg-white px-3 py-2 text-center text-lg font-bold tracking-widest uppercase"
        />
        <button
          type="submit"
          disabled={status === 'running'}
          className="rounded-md bg-stone-900 px-5 py-2 font-semibold text-white disabled:opacity-50"
        >
          {status === 'running' ? 'Debating…' : 'Run debate'}
        </button>
      </form>

      {status === 'running' && (
        <p className="mt-8 text-center text-stone-500">
          Fetching live filings and prices, then the bull, the bear and the judge speak in
          turn. On local CPU this takes a few minutes — the numbers are real, not canned.
        </p>
      )}
      {status === 'error' && (
        <p className="mt-8 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-center text-red-800">
          {error}
        </p>
      )}

      {debate && (
        <main className="mt-10 space-y-10">
          <section>
            <h2 className="text-xl font-bold">
              {debate.ticker} — last close ${lastClose?.close} ({lastClose?.date})
            </h2>
            <p className="text-sm text-stone-500">
              Price: {debate.price_history.source} · Filings: SEC EDGAR · Judge:{' '}
              {debate.llm_provider}
            </p>
            <div className="mt-4 rounded-lg border border-stone-200 bg-white p-4">
              <LineChart data={debate.price_history.points} xDataKey="date">
                <Grid />
                <XAxis />
                <ChartTooltip />
                <Line dataKey="close" stroke="#15803d" />
              </LineChart>
            </div>
          </section>

          <section className="space-y-4">
            {debate.turns.map((turn, i) => (
              <motion.article
                key={turn.role}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.15 }}
                className={`rounded-lg border bg-white p-5 ${
                  turn.role === 'bull'
                    ? 'border-l-4 border-l-green-700'
                    : 'border-l-4 border-l-red-700'
                }`}
              >
                <h3
                  className={`font-bold ${turn.role === 'bull' ? 'text-green-700' : 'text-red-700'}`}
                >
                  {turn.role === 'bull'
                    ? 'BULL — the case to buy'
                    : 'BEAR — the case to sell'}
                </h3>
                <p className="mt-2 whitespace-pre-wrap leading-relaxed">{turn.text}</p>
              </motion.article>
            ))}
          </section>

          <motion.section
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            className="rounded-lg border border-amber-300 bg-amber-50 p-5"
          >
            <h2 className="text-xl font-bold">
              Verdict: {debate.verdict.winner === 'bull' ? 'BULL wins' : 'BEAR wins'} —{' '}
              {winnerTotal} vs {loserTotal} / 30
            </h2>
            <p className="mt-2">{debate.verdict.reasons}</p>
            <div className="mt-4 rounded-lg border border-stone-200 bg-white p-4">
              <BarChart data={scoreData} xDataKey="name">
                <Grid />
                <BarXAxis />
                <ChartTooltip />
                <Bar dataKey="bull" fill="#15803d" />
                <Bar dataKey="bear" fill="#b91c1c" />
              </BarChart>
            </div>
            <dl className="mt-3 space-y-1 text-sm text-stone-600">
              {Object.entries(debate.rubric).map(([k, v]) => (
                <div key={k} className="flex gap-2">
                  <dt className="font-semibold">{k.replace('_', ' ')}:</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
          </motion.section>

          <section>
            <h2 className="text-xl font-bold">Filing excerpts cited in the debate</h2>
            <p className="text-sm text-stone-500">
              Verbatim text from the filings below — the source link opens the filing on
              sec.gov.
            </p>
            <ol className="mt-4 space-y-3">
              {debate.excerpts.map((e, i) => {
                const f = debate.filings.find((x) => x.accession === e.accession)
                const url = f
                  ? `https://www.sec.gov/Archives/edgar/data/${debate.cik}/${e.accession.replaceAll('-', '')}/${f.primary_doc}`
                  : undefined
                return (
                  <li key={i} className="rounded-lg border border-stone-200 bg-white p-4">
                    <p className="text-sm leading-relaxed">
                      [{i + 1}] {e.text}
                    </p>
                    <p className="mt-2 text-xs text-stone-500">
                      {e.form} · filed {e.filing_date} · accession {e.accession}
                      {url && (
                        <>
                          {' · '}
                          <a
                            href={url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-blue-700 underline"
                          >
                            source filing
                          </a>
                        </>
                      )}
                    </p>
                  </li>
                )
              })}
            </ol>
          </section>
        </main>
      )}

      <footer className="mt-12 border-t border-stone-200 pt-4 text-center text-xs text-stone-400">
        Every price, filing and excerpt comes from live SEC EDGAR / Yahoo Finance data at
        debate time. No figures are invented; if a source is unreachable the debate refuses
        to run instead of guessing.
      </footer>
    </div>
  )
}
