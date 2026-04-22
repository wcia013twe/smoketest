// TenX Assessment — do not modify this header
import { useEffect, useState, useCallback } from 'react'

const MIN_LEN = 5
const MAX_LEN = 200

async function api(path, opts = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `HTTP ${res.status}`)
  }
  if (res.status === 204) return null
  return res.json()
}

function MatchupView() {
  const [matchup, setMatchup] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await api('/matchup')
      setMatchup(data)
    } catch (e) {
      setError(e.message)
      setMatchup(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  const vote = async (winnerId, loserId) => {
    try {
      await api('/matchup/vote', {
        method: 'POST',
        body: JSON.stringify({ winner_id: winnerId, loser_id: loserId }),
      })
      await load()
    } catch (e) {
      setError(e.message)
    }
  }

  if (loading && !matchup) return <p>Loading…</p>
  if (error) return <p className="error">{error} — submit more posts to see matchups.</p>
  if (!matchup) return <p>No matchup available.</p>

  const { post_a, post_b } = matchup
  return (
    <div className="matchup">
      <div className="card">
        <p>{post_a.content}</p>
        <button onClick={() => vote(post_a.id, post_b.id)}>Pick this one</button>
      </div>
      <div className="card">
        <p>{post_b.content}</p>
        <button onClick={() => vote(post_b.id, post_a.id)}>Pick this one</button>
      </div>
    </div>
  )
}

function SubmitView() {
  const [content, setContent] = useState('')
  const [status, setStatus] = useState(null)

  const len = content.length
  const tooShort = len > 0 && len < MIN_LEN
  const tooLong = len > MAX_LEN
  const invalid = len < MIN_LEN || len > MAX_LEN

  const submit = async (e) => {
    e.preventDefault()
    setStatus(null)
    try {
      const post = await api('/posts', {
        method: 'POST',
        body: JSON.stringify({ content }),
      })
      setStatus({ kind: 'ok', msg: `Submitted post #${post.id}` })
      setContent('')
    } catch (err) {
      setStatus({ kind: 'err', msg: err.message })
    }
  }

  return (
    <form onSubmit={submit}>
      <label>
        <div>Your hot take</div>
        <textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Share a take between 5 and 200 characters"
        />
      </label>
      <div className="hint">
        {len}/{MAX_LEN} characters
        {tooShort && <span className="error"> — too short (min {MIN_LEN})</span>}
        {tooLong && <span className="error"> — too long (max {MAX_LEN})</span>}
      </div>
      <button type="submit" disabled={invalid}>Submit</button>
      {status?.kind === 'ok' && <p className="success">{status.msg}</p>}
      {status?.kind === 'err' && <p className="error">{status.msg}</p>}
    </form>
  )
}

function LeaderboardView() {
  const [entries, setEntries] = useState([])
  const [error, setError] = useState(null)

  useEffect(() => {
    api('/leaderboard')
      .then(setEntries)
      .catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (entries.length === 0) return <p>No posts yet. Submit one to get started.</p>

  return (
    <table>
      <thead>
        <tr>
          <th>#</th>
          <th>Content</th>
          <th>Wins</th>
          <th>Losses</th>
          <th>Score</th>
        </tr>
      </thead>
      <tbody>
        {entries.map((e) => (
          <tr key={e.id}>
            <td className="rank">{e.rank}</td>
            <td>{e.content}</td>
            <td>{e.wins}</td>
            <td>{e.losses}</td>
            <td className="score">{e.score.toFixed(3)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default function App() {
  const [tab, setTab] = useState('matchup')

  return (
    <div className="container">
      <h1>Hot Takes Tournament</h1>
      <nav>
        <button className={tab === 'matchup' ? 'active' : ''} onClick={() => setTab('matchup')}>Matchup</button>
        <button className={tab === 'submit' ? 'active' : ''} onClick={() => setTab('submit')}>Submit</button>
        <button className={tab === 'leaderboard' ? 'active' : ''} onClick={() => setTab('leaderboard')}>Leaderboard</button>
      </nav>
      {tab === 'matchup' && <MatchupView />}
      {tab === 'submit' && <SubmitView />}
      {tab === 'leaderboard' && <LeaderboardView />}
    </div>
  )
}
