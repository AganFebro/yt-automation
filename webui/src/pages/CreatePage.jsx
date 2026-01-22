import React, { useState } from 'react';
import { generateVideo } from '../api/n8n';
import LogViewer from '../components/LogViewer';
import PersonaSelector from '../components/PersonaSelector';

const CreatePage = () => {
    const [prompt, setPrompt] = useState('');
    const [persona, setPersona] = useState('historian');
    const [videoMode, setVideoMode] = useState(false);
    const [loading, setLoading] = useState(false);
    const [status, setStatus] = useState(null);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setStatus('Sending to n8n...');

        try {
            await generateVideo(prompt, persona, videoMode);
            setStatus('Generation started! Check n8n/local logs.');
        } catch (error) {
            setStatus(`Error: ${error.message}`);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="create-page" style={{
            display: 'flex',
            minHeight: '100vh',
            padding: '2rem',
            gap: '2rem',
            boxSizing: 'border-box',
            maxWidth: '1600px',
            margin: '0 auto',
            alignItems: 'stretch'
        }}>
            {/* Left Column: Form Card */}
            <div className="glass-panel" style={{
                flex: '1 1 50%', // Unified 50/50 split for balance
                padding: '2.5rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '2rem'
            }}>
                <h1 style={{
                    fontSize: '2.5rem',
                    background: 'linear-gradient(to right, #fff, #b2b2b2)',
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent',
                    margin: 0,
                    marginBottom: '0.5rem', // Added internal spacing
                    textAlign: 'center',
                    textShadow: '0 0 30px rgba(255,255,255,0.2)'
                }}>
                    Create Short
                </h1>

                <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', flex: 1 }}>
                    <div className="form-group">
                        <label style={{ marginLeft: '4px', fontSize: '0.9rem', color: 'rgba(255,255,255,0.7)', letterSpacing: '1px' }}>VIDEO IDEA / PROMPT</label>
                        <textarea
                            value={prompt}
                            onChange={(e) => setPrompt(e.target.value)}
                            placeholder="e.g. The fall of Rome in 60 seconds..."
                            rows={5}
                            className="glass-input"
                            style={{
                                resize: 'none',
                                fontFamily: '"Inter", sans-serif',
                                fontSize: '1.1rem',
                                lineHeight: '1.6',
                                background: 'rgba(0, 0, 0, 0.3)',
                                border: '1px solid rgba(255, 255, 255, 0.15)',
                                boxShadow: 'inset 0 2px 4px rgba(0,0,0,0.2)',
                                padding: '1rem' // More breathing room
                            }}
                            required
                        />
                    </div>

                    <div className="form-group">
                        <label style={{ marginLeft: '4px', fontSize: '0.9rem', color: 'rgba(255,255,255,0.7)', letterSpacing: '1px', marginBottom: '8px', display: 'block' }}></label>
                        <PersonaSelector selectedPersona={persona} onSelect={setPersona} />
                    </div>

                    {/* Video Toggle - redesigned for better width usage */}
                    <div className="glass-panel" style={{
                        padding: '1rem 1.5rem',
                        background: 'rgba(255, 255, 255, 0.03)',
                        border: '1px solid rgba(255, 255, 255, 0.05)',
                        display: 'flex',
                        alignItems: 'center', // Top align to handle multi-line text gracefully
                        gap: '15px'
                    }}>
                        <input
                            type="checkbox"
                            checked={videoMode}
                            onChange={(e) => setVideoMode(e.target.checked)}
                            id="videoMode"
                            style={{
                                width: '22px',
                                height: '22px',
                                accentColor: '#4ECDC4',
                                cursor: 'pointer',
                                marginTop: '2px'
                            }}
                        />
                        <label htmlFor="videoMode" style={{ marginBottom: 0, cursor: 'pointer', flex: 1 }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                <span style={{ fontSize: '1.1rem', color: '#fff', fontWeight: '500' }}>Generate Video (Experimental) 🎥</span>
                            </div>
                            <span style={{ fontSize: '0.85rem', color: 'rgba(255,255,255,0.5)', marginTop: '2px', display: 'block', textTransform: 'none', fontWeight: 'normal', lineHeight: '1.4' }}>
                                Generates landscape assets & animates scenes. Slower but cooler.
                            </span>
                        </label>
                    </div>

                    <div style={{ marginTop: 'auto', paddingTop: '1rem' }}>
                        <button
                            type="submit"
                            disabled={loading}
                            className="glass-button primary"
                            style={{ width: '100%', fontSize: '1.2rem', letterSpacing: '1px', padding: '1rem', fontWeight: '600' }}
                        >
                            {loading ? 'Starting Workflow...' : 'Generate Video 🚀'}
                        </button>
                    </div>
                </form>

                {status && (
                    <div className="glass-panel" style={{ padding: '1rem', background: 'rgba(78, 205, 196, 0.15)', borderColor: '#4ECDC4', textAlign: 'center' }}>
                        <strong style={{ color: '#4ECDC4' }}>Status:</strong> {status}
                    </div>
                )}
            </div>

            {/* Right Column: Logs */}
            <div style={{ flex: '1 1 50%', display: 'flex', flexDirection: 'column' }}>
                <LogViewer />
            </div>
        </div>
    );
};

export default CreatePage;
