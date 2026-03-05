import os
import sys

# Ensure src is in python path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from src.tasks.celery_app import celery_app
from src.classes.YouTube import YouTube
from src.classes.Twitter import Twitter
from src.classes.Tts import TTS
from src.cache import get_accounts

def get_account(platform: str, account_uuid: str):
    accounts = get_accounts(platform)
    for account in accounts:
        if account["id"] == account_uuid:
            return account
    raise ValueError(f"Account {account_uuid} not found for platform {platform}")

@celery_app.task(bind=True)
def generate_youtube_video_task(self, account_uuid: str):
    """
    Background task to generate and upload a YouTube Short.
    """
    self.update_state(state='PROGRESS', meta={'status': 'Loading account data...'})
    
    try:
        account = get_account("youtube", account_uuid)
        youtube = YouTube(
            account["id"],
            account["nickname"],
            account["firefox_profile"],
            account["niche"],
            account["language"]
        )
        tts = TTS()

        self.update_state(state='PROGRESS', meta={'status': 'Generating video content (this will take a while)...'})
        youtube.generate_video(tts)
        
        self.update_state(state='PROGRESS', meta={'status': 'Uploading to YouTube...'})
        youtube.upload_video()

        return {'status': 'Video generated and uploaded successfully'}
    except Exception as e:
        self.update_state(state='FAILURE', meta={'status': str(e)})
        raise e

@celery_app.task(bind=True)
def generate_twitter_post_task(self, account_uuid: str):
    """
    Background task to generate and post a Tweet.
    """
    self.update_state(state='PROGRESS', meta={'status': 'Loading account data...'})
    
    try:
        account = get_account("twitter", account_uuid)
        twitter = Twitter(
            account["id"], 
            account["nickname"], 
            account["firefox_profile"], 
            account["topic"]
        )

        self.update_state(state='PROGRESS', meta={'status': 'Generating and posting tweet...'})
        twitter.post()

        return {'status': 'Tweet posted successfully'}
    except Exception as e:
        self.update_state(state='FAILURE', meta={'status': str(e)})
        raise e
