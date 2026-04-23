from youtube_search import YoutubeSearch
import re

def get_yt_video_link(query):
    clean_query = re.sub(r'[^\w\s]', '', query).strip()

    if not clean_query:
        return [], []

    try:
        results = YoutubeSearch(clean_query, max_results=3).to_dict()

        if not results:
            short_query = " ".join(clean_query.split()[:3])
            results = YoutubeSearch(short_query, max_results=3).to_dict()

        if not results:
            return [], []

        video_titles = [video['title'] for video in results]
        video_links = [f"https://www.youtube.com/watch?v={video['id']}" for video in results]

        return video_titles, video_links

    except Exception:
        return [], []