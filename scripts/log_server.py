import asyncio
import websockets
import json
import logging

# Configure logging for the server itself
logging.basicConfig(level=logging.INFO, format='%(asctime)s | SERVER | %(message)s')
logger = logging.getLogger('LogServer')

connected_clients = set()

async def handler(websocket):
    """Handle incoming WebSocket connections."""
    # Register
    connected_clients.add(websocket)
    # logger.info(f"Client connected. Total: {len(connected_clients)}")
    
    try:
        async for message in websocket:
            # Broadcast received message to all other connected clients
            # The logger script will send messages here, and we forward them to the WebUI
            try:
                # Validate JSON (optional, but good for safety)
                data = json.loads(message)
                
                # Broadcast
                # logger.info(f"Broadcast: {data.get('message', 'no content')[:50]}...")
                if connected_clients:
                    # Create tasks for all sends
                    websockets.broadcast(connected_clients, message)
                    
            except json.JSONDecodeError:
                logger.warning(f"Received non-JSON message: {message}")
            except Exception as e:
                logger.error(f"Error handling message: {e}")
                
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        # Unregister
        connected_clients.remove(websocket)
        # logger.info(f"Client disconnected. Total: {len(connected_clients)}")

async def main():
    logger.info("Starting Log Server on localhost:8765...")
    async with websockets.serve(handler, "localhost", 8765):
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped.")
