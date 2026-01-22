import React from 'react';

const PersonaSelector = ({ selectedPersona, onSelect }) => {
    const personas = [
        { id: 'historian', name: 'The Historian', icon: '📜' },
        { id: 'business_ceo', name: 'The CEO', icon: '💼' },
    ];

    return (
        <div className="persona-selector">
            <label style={{ display: 'block', marginBottom: '10px', color: 'rgba(255,255,255,0.6)', fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '1px' }}>
                Select Persona
            </label>
            <div className="persona-grid" style={{ display: 'flex', gap: '15px' }}>
                {personas.map((persona) => (
                    <div
                        key={persona.id}
                        onClick={() => onSelect(persona.id)}
                        className={`glass-panel ${selectedPersona === persona.id ? 'active' : ''}`}
                        style={{
                            flex: 1,
                            padding: '1.5rem',
                            cursor: 'pointer',
                            textAlign: 'center',
                            border: selectedPersona === persona.id ? '1px solid #4ECDC4' : '1px solid rgba(255,255,255,0.1)',
                            background: selectedPersona === persona.id ? 'rgba(78, 205, 196, 0.1)' : 'rgba(0,0,0,0.2)',
                            transition: 'all 0.3s ease',
                            display: 'flex',
                            flexDirection: 'column',
                            alignItems: 'center',
                            gap: '10px'
                        }}
                    >
                        <span style={{ fontSize: '2.5rem', filter: selectedPersona === persona.id ? 'drop-shadow(0 0 10px rgba(78,205,196,0.5))' : 'none' }}>
                            {persona.icon}
                        </span>
                        <span style={{ fontWeight: '500', color: selectedPersona === persona.id ? '#4ECDC4' : '#ccc' }}>
                            {persona.name}
                        </span>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default PersonaSelector;
