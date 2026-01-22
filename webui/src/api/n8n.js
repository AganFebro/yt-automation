export const API_BASE_URL = '/webhook'; // Proxy handles forwarding to http://localhost:5678

export const generateVideo = async (prompt, personaId, videoMode = false) => {
  const response = await fetch(`${API_BASE_URL}/generate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      prompt,
      persona_id: personaId,
      video_mode: videoMode,
      timestamp: new Date().toISOString(),
    }),
  });
  return response.json();
};

export const checkStatus = async (generationId) => {
  // Polling endpoint would go here
  // For MVP, we might just rely on checking the file system via a local server or simple delays
  console.log('Checking status for:', generationId);
  return { status: 'processing' };
};
