import React, { useState, useEffect, useRef } from 'react';

const LogViewer = () => {
    const [logs, setLogs] = useState([]);
    const [connected, setConnected] = useState(false);
    const logsEndRef = useRef(null);
    const wsRef = useRef(null);

    // Auto-scroll to bottom
    const scrollToBottom = () => {
        logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => {
        scrollToBottom();
    }, [logs]);

    useEffect(() => {
        const connect = () => {
            const ws = new WebSocket('ws://localhost:8765');
            wsRef.current = ws;

            ws.onopen = () => {
                setConnected(true);
                // console.log('Connected to Log Server');
                setLogs(prev => [...prev, { timestamp: new Date().toLocaleTimeString(), level: 'SYSTEM', message: 'Connected to Log Server' }]);
            };

            ws.onmessage = (event) => {
                try {
                    const logData = JSON.parse(event.data);

                    setLogs(prev => {
                        // Deduplicate: Don't add if identical to ANY of the last 3 logs (ignoring timestamp)
                        // This handles race conditions where the same log arrives slightly spaced out
                        const recentLogs = prev.slice(-3);
                        const isDuplicate = recentLogs.some(log => log.message === logData.message);

                        if (isDuplicate) {
                            return prev;
                        }

                        const newLogs = [...prev, logData];
                        if (newLogs.length > 500) {
                            return newLogs.slice(newLogs.length - 500);
                        }
                        return newLogs;
                    });

                } catch (e) {
                    console.error("Invalid log format:", event.data);
                }
            };

            ws.onclose = () => {
                setConnected(false);
                // console.log('Disconnected from Log Server. Reconnecting in 3s...');
                setTimeout(connect, 3000);
            };

            ws.onerror = (err) => {
                console.error('WebSocket error:', err);
                ws.close();
            };
        };

        connect();

        return () => {
            if (wsRef.current) {
                wsRef.current.close();
            }
        };
    }, []);

    const getLevelColor = (level) => {
        switch (level) {
            case 'INFO': return '#4CAF50';
            case 'WARNING': return '#FFC107';
            case 'ERROR': return '#F44336';
            case 'DEBUG': return '#2196F3';
            case 'SYSTEM': return '#9E9E9E';
            default: return '#ddd';
        }
    };

    return (
        <div className="glass-panel" style={{
            display: 'flex',
            flexDirection: 'column',
            fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
            height: '100%',
            overflow: 'hidden', // Scroll handled by internal div
            textAlign: 'left',
            background: 'rgba(0, 0, 0, 0.4)'
        }}>
            <div style={{
                borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
                marginBottom: '10px',
                paddingBottom: '10px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                position: 'sticky',
                top: 0,
                zIndex: 10
            }}>
                <span style={{ color: '#fff', fontWeight: 'bold', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '1.2rem' }}>📜</span> Live Build Logs
                </span>
                <span style={{
                    fontSize: '0.8rem',
                    color: connected ? '#4CAF50' : '#F44336',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    background: 'rgba(0,0,0,0.3)',
                    padding: '4px 8px',
                    borderRadius: '12px'
                }}>
                    <span style={{
                        width: '8px', height: '8px', borderRadius: '50%',
                        backgroundColor: connected ? '#4CAF50' : '#F44336',
                        boxShadow: connected ? '0 0 8px #4CAF50' : 'none'
                    }}></span>
                    {connected ? 'Live' : 'Disconnected'}
                </span>
            </div>

            <div style={{
                display: 'flex',
                flexDirection: 'column',
                gap: '6px',
                flex: 1,
                overflowY: 'auto',
                padding: '1rem'
            }}>
                {logs.length === 0 && (
                    <div style={{ color: 'rgba(255,255,255,0.3)', fontStyle: 'italic', padding: '20px', textAlign: 'center' }}>
                        Waiting for automation logs...
                    </div>
                )}
                {logs.map((log, index) => (
                    <div key={index} style={{ display: 'flex', gap: '15px', fontSize: '0.85rem', lineHeight: '1.5' }}>
                        <span style={{ color: 'rgba(255,255,255,0.4)', minWidth: '70px' }}>{log.timestamp}</span>
                        <span style={{
                            color: getLevelColor(log.level),
                            minWidth: '70px',
                            fontWeight: '600',
                            textTransform: 'uppercase',
                            fontSize: '0.8rem',
                            paddingTop: '3px'
                        }}>{log.level}</span>
                        <span style={{ color: '#e0e0e0', whiteSpace: 'pre-wrap', flex: 1 }}>{log.message}</span>
                    </div>
                ))}
                <div ref={logsEndRef} />
            </div>
        </div>
    );
};

export default LogViewer;
