import { useState, useEffect } from 'react'
import { supabase } from '../supabaseClient'

export default function Dashboard({ session }) {
  const [companies, setCompanies] = useState([])
  const [stats, setStats] = useState({ sent: 0, pending: 0, failed: 0 })
  const [selectedCompanies, setSelectedCompanies] = useState([])
  const [geminiKey, setGeminiKey] = useState(localStorage.getItem('geminiKey') || '')
  
  const [duration, setDuration] = useState('1 Month')
  const [dates, setDates] = useState('May - June 2026')
  const [resumeFile, setResumeFile] = useState(null)
  
  const [showModal, setShowModal] = useState(false)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')
  const [showPreviewModal, setShowPreviewModal] = useState(false)
  const [previewContent, setPreviewContent] = useState('')
  
  const [fullName, setFullName] = useState(localStorage.getItem('fullName') || '')
  const [college, setCollege] = useState(localStorage.getItem('college') || 'Mar Athanasius College of Engineering Kothamangalam')
  const [branch, setBranch] = useState(localStorage.getItem('branch') || 'B.Tech Computer Science and Engineering')
  const [year, setYear] = useState(localStorage.getItem('year') || 'Second Year')
  const [bridgeUrl, setBridgeUrl] = useState(localStorage.getItem('bridgeUrl') || '')
  
  const [history, setHistory] = useState([])
  const [showHistoryModal, setShowHistoryModal] = useState(false)
  const [resumeParsed, setResumeParsed] = useState(null)
  const [historyFilter, setHistoryFilter] = useState('all')

  const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

  useEffect(() => {
    fetchStats()
    fetchCompanies()
    fetchHistory()
    localStorage.setItem('geminiKey', geminiKey)
    localStorage.setItem('fullName', fullName)
    localStorage.setItem('college', college)
    localStorage.setItem('branch', branch)
    localStorage.setItem('year', year)
    localStorage.setItem('bridgeUrl', bridgeUrl)
  }, [geminiKey, session, fullName, college, branch, year, bridgeUrl])

  const headers = {
    'Authorization': `Bearer ${session?.access_token}`
  }

  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_URL}/api/stats`, { headers })
      const data = await res.json()
      if (data.success) setStats(data.stats)
    } catch(e) {}
  }

  const fetchCompanies = async () => {
    try {
      const res = await fetch(`${API_URL}/api/companies`, { headers })
      const data = await res.json()
      if (data.success) setCompanies(data.data)
    } catch(e) {}
  }

  const fetchHistory = async () => {
    try {
      const res = await fetch(`${API_URL}/api/email_history`, { headers })
      const data = await res.json()
      if (data.success) setHistory(data.data)
    } catch(e) {}
  }

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!resumeFile) return
    setLoading(true)
    const formData = new FormData()
    formData.append('resume', resumeFile)
    
    try {
      const res = await fetch(`${API_URL}/api/upload_resume`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${session?.access_token}` },
        body: formData
      })
      const data = await res.json()
      if (data.success) setMessage('Resume uploaded!')
      else setMessage(data.error)
    } catch(e) {}
    setLoading(false)
  }

  const handleScrape = async () => {
    setLoading(true)
    setMessage('Scraping...')
    try {
      const res = await fetch(`${API_URL}/api/scrape`, { method: 'POST', headers })
      const data = await res.json()
      if (data.success) {
        setMessage('Scraping done!')
        fetchCompanies()
      } else setMessage(data.error)
    } catch(e) {}
    setLoading(false)
  }

  const handleSelect = (id) => {
    setSelectedCompanies(prev => 
      prev.includes(id) ? prev.filter(c => c !== id) : [...prev, id]
    )
  }

  const handlePreview = async () => {
    if (selectedCompanies.length === 0) {
      alert("Please select at least one company to preview.")
      return
    }
    if (!geminiKey) {
      alert("Please provide a Gemini API Key in Settings.")
      return
    }
    
    setLoading(true)
    setMessage('Generating preview...')
    try {
      const res = await fetch(`${API_URL}/api/preview_email`, {
        method: 'POST',
        headers: {
          ...headers,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          company_id: selectedCompanies[0],
          gemini_api_key: geminiKey,
          duration: duration,
          dates: dates,
          full_name: fullName,
          college: college,
          branch: branch,
          year_of_study: year
        })
      })
      const data = await res.json()
      if (data.success) {
        setPreviewContent(data.content)
        setShowPreviewModal(true)
        setMessage('')
      } else {
        alert("Error: " + data.error)
        setMessage(data.error)
      }
    } catch(e) {
      console.error(e)
      alert("Failed to connect to backend.")
    }
    setLoading(false)
  }

  const handleSend = async () => {
    if (!bridgeUrl || !geminiKey) {
      alert("Missing Google Bridge URL or Gemini Key")
      return
    }
    setLoading(true)
    setMessage('Queueing emails...')
    try {
      const res = await fetch(`${API_URL}/api/queue_emails`, {
        method: 'POST',
        headers: {
          ...headers,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          bridge_url: bridgeUrl,
          company_ids: selectedCompanies,
          duration: duration,
          dates: dates,
          gemini_api_key: geminiKey,
          full_name: fullName,
          college: college,
          branch: branch,
          year_of_study: year
        })
      })
      const data = await res.json()
      if (data.success) {
        setMessage(data.message)
        setShowModal(false)
        fetchStats()
      } else setMessage("Error: " + data.error)
    } catch(e) {}
    setLoading(false)
  }

  return (
    <div className="container" style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '2rem', alignItems: 'center' }}>
        <h1 className="brand" style={{ background: 'linear-gradient(to right, #818cf8, #c084fc)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', margin: 0 }}>InternAI</h1>
        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <button className="btn btn-outline" style={{ background: 'transparent', border: '1px solid var(--primary)', color: 'var(--primary)', padding: '0.5rem 1rem', borderRadius: '8px', cursor: 'pointer' }} onClick={() => supabase.auth.signOut()}>Sign Out</button>
        </div>
      </header>
      
      {message && <div style={{ padding: '1rem', background: 'rgba(16, 185, 129, 0.2)', border: '1px solid var(--success)', color: '#6ee7b7', borderRadius: '8px', marginBottom: '1rem' }}>{message}</div>}

      <div className="stat-container">
        <div className="glass-card stat-box" onClick={() => {setHistoryFilter('sent'); setShowHistoryModal(true)}} style={{ flex: 1, padding: '1.5rem', textAlign: 'center', cursor: 'pointer' }}><h3 style={{ color: 'var(--success)', fontSize: '2rem' }}>{stats.sent}</h3><p>Sent</p></div>
        <div className="glass-card stat-box" onClick={() => {setHistoryFilter('pending'); setShowHistoryModal(true)}} style={{ flex: 1, padding: '1.5rem', textAlign: 'center', cursor: 'pointer' }}><h3 style={{ color: 'var(--warning)', fontSize: '2rem' }}>{stats.pending}</h3><p>Pending</p></div>
        <div className="glass-card stat-box" onClick={() => {setHistoryFilter('failed'); setShowHistoryModal(true)}} style={{ flex: 1, padding: '1.5rem', textAlign: 'center', cursor: 'pointer' }}><h3 style={{ color: 'var(--danger)', fontSize: '2rem' }}>{stats.failed}</h3><p>Failed</p></div>
      </div>

      <div className="dashboard-grid">
        <div className="glass-card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem', background: 'var(--bg-card)', backdropFilter: 'blur(16px)', border: '1px solid var(--border)', borderRadius: '16px', padding: '2rem' }}>
          <h3>Settings & Preferences</h3>
          <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Full Name</label>
          <input type="text" placeholder="Your Name" value={fullName} onChange={e => setFullName(e.target.value)} style={{ padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border)', background: 'rgba(0,0,0,0.2)', color: 'white' }} />
          
          <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Gemini API Key</label>
          <input type="password" placeholder="Key" value={geminiKey} onChange={e => setGeminiKey(e.target.value)} style={{ padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border)', background: 'rgba(0,0,0,0.2)', color: 'white' }} />
          
          <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Duration / Month</label>
          <input type="text" placeholder="1 Month" value={duration} onChange={e => setDuration(e.target.value)} style={{ padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border)', background: 'rgba(0,0,0,0.2)', color: 'white' }} />
          
          <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Target Date</label>
          <input type="text" placeholder="Dates" value={dates} onChange={e => setDates(e.target.value)} style={{ padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border)', background: 'rgba(0,0,0,0.2)', color: 'white' }} />
          
          <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Branch</label>
          <select value={branch} onChange={e => setBranch(e.target.value)} style={{ padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border)', background: 'rgba(0,0,0,0.2)', color: 'white' }}>
            <option value="B.Tech Computer Science and Engineering" style={{ background: '#111' }}>B.Tech Computer Science and Engineering</option>
            <option value="B.Tech Computer Science and Engineering (Data Science)" style={{ background: '#111' }}>B.Tech Computer Science and Engineering (Data Science)</option>
          </select>

          <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
            Google Bridge URL 
            <a href="https://github.com/Devadathan69/InternAI/blob/main/backend/bridge_setup.md" target="_blank" style={{ color: 'var(--primary)', textDecoration: 'none' }}>Setup Guide</a>
          </label>
          <input type="text" placeholder="https://script.google.com/macros/s/..." value={bridgeUrl} onChange={e => setBridgeUrl(e.target.value)} style={{ padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border)', background: 'rgba(0,0,0,0.2)', color: 'white' }} />

          <h3 style={{ marginTop: '1rem' }}>Upload Resume</h3>
          <form onSubmit={handleUpload}>
            <input type="file" accept=".pdf" onChange={e => setResumeFile(e.target.files[0])} style={{ marginBottom: '1rem', width: '100%' }} />
            <button className="btn" disabled={loading} style={{ width: '100%', background: 'var(--primary)', color: 'white', padding: '0.75rem', borderRadius: '8px', border: 'none', cursor: 'pointer' }}>Upload & Parse</button>
          </form>

          <h3 style={{ marginTop: '1rem' }}>Scrape Leads</h3>
          <button className="btn btn-outline" onClick={handleScrape} disabled={loading} style={{ background: 'transparent', border: '1px solid var(--primary)', color: 'var(--primary)', padding: '0.75rem', borderRadius: '8px', cursor: 'pointer' }}>Find Companies</button>
        </div>

        <div className="glass-card" style={{ background: 'var(--bg-card)', backdropFilter: 'blur(16px)', border: '1px solid var(--border)', borderRadius: '16px', padding: '2rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3>Select Companies</h3>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button className="btn btn-outline" disabled={selectedCompanies.length === 0 || loading} onClick={handlePreview} style={{ background: 'transparent', border: '1px solid var(--primary)', color: 'var(--primary)', padding: '0.5rem 1rem', borderRadius: '8px', cursor: selectedCompanies.length ? 'pointer' : 'not-allowed', opacity: selectedCompanies.length ? 1 : 0.5 }}>
                Preview
              </button>
              <button className="btn" disabled={selectedCompanies.length === 0} onClick={() => setShowModal(true)} style={{ background: 'var(--primary)', color: 'white', padding: '0.5rem 1rem', borderRadius: '8px', border: 'none', cursor: selectedCompanies.length ? 'pointer' : 'not-allowed', opacity: selectedCompanies.length ? 1 : 0.5 }}>
                Send Applications
              </button>
            </div>
          </div>
          
          <div className="company-list" style={{ marginTop: '1rem', display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '500px', overflowY: 'auto', paddingRight: '10px' }}>
            {companies.map(c => (
              <label key={c.id} className="company-card" style={{ display: 'flex', gap: '1rem', padding: '1rem', background: 'rgba(255,255,255,0.05)', borderRadius: '8px', cursor: 'pointer', border: '1px solid transparent', transition: '0.2s' }}>
                <input type="checkbox" checked={selectedCompanies.includes(c.id)} onChange={() => handleSelect(c.id)} disabled={!c.email} />
                <div>
                  <strong>{c.name}</strong>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{c.email || 'No email found'}</div>
                </div>
              </label>
            ))}
            {companies.length === 0 && <p style={{ color: 'var(--text-muted)' }}>Click 'Find Companies' to get started.</p>}
          </div>
        </div>
      </div>

      {showModal && (
        <div className="modal" style={{ position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(5px)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '1rem' }}>
          <div className="glass-card modal-content" style={{ width: '450px', maxWidth: '100%', background: 'var(--bg-dark)', padding: '2rem', borderRadius: '16px', border: '1px solid var(--primary)' }}>
            <h2>Confirm Submission</h2>
            <p style={{ margin: '1rem 0', color: 'var(--text-muted)' }}>Ready to send applications to the selected companies using your Google Script Bridge?</p>
            <div style={{ display: 'flex', gap: '1rem' }}>
              <button className="btn" onClick={handleSend} disabled={loading} style={{ flex: 1, background: 'var(--primary)', color: 'white', padding: '0.75rem', borderRadius: '8px', border: 'none', cursor: 'pointer' }}>Submit Now</button>
              <button className="btn btn-outline" onClick={() => setShowModal(false)} style={{ flex: 1, background: 'transparent', border: '1px solid var(--text-muted)', color: 'var(--text-main)', padding: '0.75rem', borderRadius: '8px', cursor: 'pointer' }}>Wait</button>
            </div>
          </div>
        </div>
      )}

      {showPreviewModal && (
        <div className="modal" style={{ position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(5px)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '1rem' }}>
          <div className="glass-card modal-content" style={{ width: '800px', maxWidth: '100%', background: 'var(--bg-dark)', padding: '2rem', borderRadius: '16px', border: '1px solid var(--primary)', maxHeight: '90vh', overflowY: 'auto' }}>
            <h2>Email Preview</h2>
            <p style={{ margin: '0.5rem 0', fontSize: '0.85rem', color: 'var(--text-muted)' }}>This is a sample generated for the first selected company.</p>
            <div style={{ background: 'rgba(0,0,0,0.3)', padding: '1.5rem', borderRadius: '8px', border: '1px solid var(--border)', whiteSpace: 'pre-wrap', marginBottom: '1.5rem', lineHeight: '1.6' }}>
              {previewContent}
            </div>
            <div style={{ display: 'flex', gap: '1rem', justifyContent: 'flex-end' }}>
              <button className="btn" onClick={() => setShowPreviewModal(false)} style={{ background: 'var(--primary)', color: 'white', padding: '0.75rem 1.5rem', borderRadius: '8px', border: 'none', cursor: 'pointer' }}>Close Preview</button>
            </div>
          </div>
        </div>
      )}

      {showHistoryModal && (
        <div className="modal" style={{ position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(5px)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '1rem' }}>
          <div className="glass-card modal-content" style={{ width: '900px', maxWidth: '100%', background: 'var(--bg-dark)', padding: '2rem', borderRadius: '16px', border: '1px solid var(--primary)', maxHeight: '90vh', overflowY: 'auto' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <h2 style={{ margin: 0 }}>Application History</h2>
                {historyFilter !== 'all' && (
                  <span style={{ background: 'rgba(255,255,255,0.1)', padding: '0.2rem 0.6rem', borderRadius: '4px', fontSize: '0.8rem', textTransform: 'capitalize' }}>
                    Filtering: {historyFilter}
                    <button onClick={() => setHistoryFilter('all')} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', marginLeft: '0.5rem', cursor: 'pointer' }}>&times;</button>
                  </span>
                )}
              </div>
              <button onClick={() => setShowHistoryModal(false)} style={{ background: 'transparent', border: 'none', color: 'white', fontSize: '1.5rem', cursor: 'pointer' }}>&times;</button>
            </div>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ textAlign: 'left', borderBottom: '1px solid var(--border)', color: 'var(--text-muted)' }}>
                  <th style={{ padding: '1rem 0' }}>Company</th>
                  <th>Status</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {history
                  .filter(log => {
                    if (historyFilter === 'all') return true;
                    if (historyFilter === 'sent') return log.status.startsWith('sent');
                    if (historyFilter === 'pending') return log.status.startsWith('pending') || log.status.startsWith('generating');
                    if (historyFilter === 'failed') return log.status.startsWith('failed');
                    return true;
                  })
                  .map(log => (
                  <tr key={log.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                    <td style={{ padding: '1rem 0' }}>{log.companies?.name || 'Unknown'}</td>
                    <td>
                      <span style={{ 
                        padding: '0.2rem 0.6rem', 
                        borderRadius: '4px', 
                        fontSize: '0.8rem', 
                        background: log.status.startsWith('sent') ? 'rgba(16, 185, 129, 0.2)' : (log.status.startsWith('failed') ? 'rgba(239, 68, 68, 0.2)' : 'rgba(245, 158, 11, 0.2)'), 
                        color: log.status.startsWith('sent') ? '#6ee7b7' : (log.status.startsWith('failed') ? '#fca5a5' : '#fcd34d'),
                        whiteSpace: 'nowrap',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        display: 'inline-block',
                        maxWidth: '200px'
                      }} title={log.status}>
                        {log.status}
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{new Date(log.timestamp).toLocaleDateString()}</td>
                  </tr>
                ))}
                {history.length === 0 && (
                  <tr>
                    <td colSpan="3" style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>No applications sent yet.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
