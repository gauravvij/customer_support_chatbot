#!/usr/bin/env python3
"""
Continuous inference script that automatically queries the chatbot.

Runs every 5 minutes and:
- Sends follow-up messages to existing chats (if < 10 messages)
- Maintains up to 6 concurrent chats
- Creates new chats when needed
- Uses Deepseek V4 Flash from OpenRouter

Usage:
    python inference.py --api-url http://localhost:5000
"""
import requests
import time
import random
import logging
import argparse
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class InferenceClient:
    """Client for continuous inference against the chatbot API."""
    
    def __init__(self, api_url: str = "http://localhost:5000"):
        """
        Initialize inference client.
        
        Args:
            api_url: Base URL of the chatbot API
        """
        self.api_url = api_url.rstrip('/')
        self.session = requests.Session()
        
        # Sample questions for initial queries and follow-ups
        self.initial_questions = [
            "What pricing plans do you offer?",
            "How do I get started with your service?",
            "What security measures do you have in place?",
            "Can you troubleshoot this issue I'm experiencing?",
            "What features are included in the enterprise plan?",
            "Do you offer technical support?",
            "How can I integrate your API?",
            "What's your refund policy?",
            "Do you have documentation available?",
            "Can you explain your company's mission?",
        ]
        
        self.followup_questions = [
            "Can you provide more details on that?",
            "How does that compare to other solutions?",
            "What's the typical timeline for implementation?",
            "Are there any limitations I should know about?",
            "Can you provide an example?",
            "What are the next steps?",
            "Do you have any case studies or testimonials?",
            "How much does that cost?",
            "Can you explain that in more detail?",
            "What support is available after setup?",
            "Are there any best practices I should follow?",
            "How long does the onboarding process take?",
        ]
        
        # Track stats
        self.stats = {
            "start_time": datetime.utcnow(),
            "api_calls": 0,
            "chats_created": 0,
            "messages_sent": 0,
            "errors": 0,
            "runs": 0
        }
    
    def _check_api_health(self) -> bool:
        """Check if API is healthy."""
        try:
            response = self.session.get(f"{self.api_url}/health", timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
    
    def _get_active_chats(self) -> List[str]:
        """Get list of active chats that can receive messages."""
        try:
            response = self.session.get(
                f"{self.api_url}/api/chats/active?max_count=6",
                timeout=10
            )
            self.stats["api_calls"] += 1
            
            if response.status_code == 200:
                data = response.json()
                return data.get("active_chats", [])
            else:
                logger.error(f"Failed to get active chats: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Error getting active chats: {e}")
            self.stats["errors"] += 1
            return []
    
    def _get_all_chats(self) -> List[Dict]:
        """Get metadata for all chats."""
        try:
            response = self.session.get(
                f"{self.api_url}/api/chats",
                timeout=10
            )
            self.stats["api_calls"] += 1
            
            if response.status_code == 200:
                data = response.json()
                return data.get("chats", [])
            else:
                logger.error(f"Failed to get chats: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Error getting chats: {e}")
            self.stats["errors"] += 1
            return []
    
    def _create_chat(self) -> Optional[str]:
        """Create a new chat and return its ID."""
        try:
            response = self.session.post(
                f"{self.api_url}/api/chat/create",
                timeout=10
            )
            self.stats["api_calls"] += 1
            
            if response.status_code == 201:
                data = response.json()
                chat_id = data.get("chat_id")
                logger.info(f"Created new chat: {chat_id}")
                self.stats["chats_created"] += 1
                return chat_id
            else:
                logger.error(f"Failed to create chat: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error creating chat: {e}")
            self.stats["errors"] += 1
            return None
    
    def _send_message(self, chat_id: str, message: str) -> bool:
        """
        Send a message to a chat.
        
        Args:
            chat_id: Chat ID
            message: Message content
        
        Returns:
            True if successful, False otherwise
        """
        try:
            response = self.session.post(
                f"{self.api_url}/api/chat/{chat_id}/message",
                json={"message": message, "include_sources": True},
                timeout=30
            )
            self.stats["api_calls"] += 1
            
            if response.status_code == 200:
                data = response.json()
                message_count = data.get("message_count", 0)
                logger.info(
                    f"Message sent to {chat_id} "
                    f"(messages: {message_count}, "
                    f"latency: {data.get('latency_ms', 'N/A')}ms)"
                )
                self.stats["messages_sent"] += 1
                return True
            elif response.status_code == 400:
                logger.warning(
                    f"Cannot send message to {chat_id}: {response.json().get('error')}"
                )
                return False
            else:
                logger.error(f"Failed to send message: {response.status_code}")
                self.stats["errors"] += 1
                return False
        except Exception as e:
            logger.error(f"Error sending message to {chat_id}: {e}")
            self.stats["errors"] += 1
            return False
    
    def _cleanup_old_chats(self, keep_count: int = 6) -> None:
        """Delete old chats, keeping only the most recent ones."""
        try:
            response = self.session.post(
                f"{self.api_url}/api/chats/cleanup",
                json={"keep_count": keep_count},
                timeout=10
            )
            self.stats["api_calls"] += 1
            
            if response.status_code == 200:
                data = response.json()
                deleted = data.get("deleted_count", 0)
                remaining = data.get("remaining_chats", 0)
                if deleted > 0:
                    logger.info(f"Cleaned up {deleted} old chats, {remaining} remaining")
            else:
                logger.error(f"Cleanup failed: {response.status_code}")
        except Exception as e:
            logger.error(f"Error cleaning up chats: {e}")
    
    def run_once(self) -> Dict[str, int]:
        """
        Run one inference cycle.
        
        Returns:
            Stats dict with counts for this cycle
        """
        logger.info("=" * 60)
        logger.info("Starting inference cycle")
        
        cycle_stats = {
            "messages_sent": 0,
            "chats_created": 0,
            "chats_available": 0
        }
        
        # Check API health
        if not self._check_api_health():
            logger.error("API is not healthy, skipping cycle")
            self.stats["errors"] += 1
            return cycle_stats
        
        # Get all chats
        all_chats = self._get_all_chats()
        logger.info(f"Total chats: {len(all_chats)}")
        
        # Get active chats (those that can receive messages)
        active_chats = self._get_active_chats()
        logger.info(f"Active chats (< 10 messages): {len(active_chats)}")
        cycle_stats["chats_available"] = len(active_chats)
        
        # Send follow-up messages to active chats
        messages_sent_this_cycle = 0
        if active_chats:
            # Send a message to each active chat (or a random selection if many)
            chats_to_message = active_chats[:3] if len(active_chats) > 3 else active_chats
            
            for chat_id in chats_to_message:
                # Choose a follow-up question
                question = random.choice(self.followup_questions)
                logger.info(f"Sending follow-up to {chat_id}: {question}")
                
                if self._send_message(chat_id, question):
                    messages_sent_this_cycle += 1
                
                # Small delay between messages
                time.sleep(0.5)
        
        cycle_stats["messages_sent"] = messages_sent_this_cycle
        
        # Create new chats if we have fewer than 6
        current_chat_count = len(all_chats)
        target_chat_count = 6
        
        if current_chat_count < target_chat_count:
            chats_to_create = target_chat_count - current_chat_count
            logger.info(f"Need to create {chats_to_create} new chats")
            
            for _ in range(chats_to_create):
                new_chat_id = self._create_chat()
                if new_chat_id:
                    cycle_stats["chats_created"] += 1
                    
                    # Send initial question to new chat
                    question = random.choice(self.initial_questions)
                    logger.info(f"Sending initial message to {new_chat_id}: {question}")
                    
                    if self._send_message(new_chat_id, question):
                        messages_sent_this_cycle += 1
                    
                    # Small delay between creating chats
                    time.sleep(0.5)
        else:
            logger.info(f"Already at target chat count ({current_chat_count})")
        
        # Cleanup old chats if we exceed the target count
        if current_chat_count > target_chat_count:
            logger.info(f"Exceeding target chat count ({current_chat_count} > {target_chat_count})")
            self._cleanup_old_chats(keep_count=target_chat_count)
        
        # Update total stats
        self.stats["messages_sent"] += messages_sent_this_cycle
        self.stats["chats_created"] += cycle_stats["chats_created"]
        self.stats["runs"] += 1
        
        logger.info("Inference cycle complete")
        logger.info(f"Sent {messages_sent_this_cycle} messages this cycle")
        logger.info(f"Created {cycle_stats['chats_created']} new chats this cycle")
        logger.info("=" * 60)
        
        return cycle_stats
    
    def print_stats(self) -> None:
        """Print collected statistics."""
        elapsed = datetime.utcnow() - self.stats["start_time"]
        hours = elapsed.total_seconds() / 3600
        
        logger.info("\n" + "=" * 60)
        logger.info("INFERENCE STATISTICS")
        logger.info("=" * 60)
        logger.info(f"Runtime: {elapsed}")
        logger.info(f"Cycles run: {self.stats['runs']}")
        logger.info(f"Total API calls: {self.stats['api_calls']}")
        logger.info(f"Messages sent: {self.stats['messages_sent']}")
        logger.info(f"Chats created: {self.stats['chats_created']}")
        logger.info(f"Errors: {self.stats['errors']}")
        logger.info("=" * 60 + "\n")
    
    def run_continuous(self, interval_minutes: int = 5) -> None:
        """
        Run inference continuously at specified interval.
        
        Args:
            interval_minutes: Interval between cycles in minutes
        """
        interval_seconds = interval_minutes * 60
        
        logger.info(f"Starting continuous inference (interval: {interval_minutes} minutes)")
        logger.info("Press Ctrl+C to stop")
        
        try:
            while True:
                self.run_once()
                
                # Print stats every 10 cycles
                if self.stats["runs"] % 10 == 0:
                    self.print_stats()
                
                logger.info(f"Waiting {interval_minutes} minutes until next cycle...")
                time.sleep(interval_seconds)
        
        except KeyboardInterrupt:
            logger.info("\nShutdown requested")
            self.print_stats()
            logger.info("Inference stopped")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Continuous inference script for customer support chatbot"
    )
    parser.add_argument(
        '--api-url',
        default='http://localhost:5000',
        help='Base URL of the chatbot API (default: http://localhost:5000)'
    )
    parser.add_argument(
        '--interval',
        type=int,
        default=5,
        help='Interval between cycles in minutes (default: 5)'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Run only one cycle and exit'
    )
    
    args = parser.parse_args()
    
    client = InferenceClient(api_url=args.api_url)
    
    if args.once:
        logger.info("Running single inference cycle...")
        client.run_once()
        client.print_stats()
    else:
        client.run_continuous(interval_minutes=args.interval)


if __name__ == '__main__':
    main()
