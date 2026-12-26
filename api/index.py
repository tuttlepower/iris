from flask import Flask, redirect,render_template,session, url_for, request,jsonify,send_from_directory
from flask import jsonify
import datetime
import requests
from supabase import create_client, Client
import os
from . import iris
from flask_cors import CORS

app = Flask(__name__)
CORS(app) #, resources={r"/*": {"origins": "https://tuttlepower.github.io"}})
# Supabase setup
url = "https://bnmeoegpseguowtfulja.supabase.co"
key = os.environ.get('SUPABASE_KEY')
supabase: Client = create_client(url, key)

@app.route('/api/getData', methods=['GET'])
def get_data():
    data = supabase.table("feeds").select("*").execute()
    return jsonify(data.data)

@app.route('/')
def home():
    return jsonify('Hello, World!')

@app.route('/time')
def data():
    x = datetime.datetime.now()
    return jsonify(x)

@app.route('/rss')
def get_rss():
    try:
        x = requests.get('https://back.nber.org/rss/new.xml', timeout=5)  # Timeout in seconds
    # Process response here
    except requests.exceptions.Timeout:
        x = ('Request timeout')
    #print the response text (the content of the requested file):
    return x.text

@app.route('/user/<username>')
def show_user_profile(username):
    # show the user profile for that user
    return 'User %s' % username

FEEDS = {
    'sp1': 'https://engineering.atspotify.com/feed',
    'sp2': 'https://engineering.atspotify.com/feed/',
    'sp3': 'https://engineering.atspotify.com/rss.xml',
    'fred1': 'https://fredblog.stlouisfed.org/feed/',
    'fred2': 'https://news.research.stlouisfed.org/feed/',
    'nber1': 'https://www.nber.org/rss/releases.xml',
    'bw': 'https://www.bloomberg.com/feeds/wealth/news.rss',
    'be': 'https://feeds.bloomberg.com/economics/news.rss',
    'tr1': 'https://ir.thomsonreuters.com/rss/news-releases.xml',
    'tr2': 'https://ir.thomsonreuters.com/rss/sec-filings.xml?items=15',
    'ax1': 'https://export.arxiv.org/api/query?search_query=cat:cs.*&sortBy=submittedDate&sortOrder=descending&max_results=15',
    'ax2': 'https://export.arxiv.org/api/query?search_query=cat:q-fin.*&sortBy=submittedDate&sortOrder=descending&max_results=15',
    'ax3': 'https://rss.arxiv.org/rss/q-fin',
    'NBER papers': 'https://back.nber.org/rss/new.xml',
    'Journal of Labor Economics': 'https://www.journals.uchicago.edu/action/showFeed?type=etoc&feed=rss&jc=jole',
    'Journal of Political Economy': 'https://www.journals.uchicago.edu/action/showFeed?type=etoc&feed=rss&jc=jpe',
    'arXiv CS': 'http://export.arxiv.org/rss/cs',
    'arXiv Quant Finance': 'http://export.arxiv.org/rss/q-fin',
    'NBER releases': 'https://back.nber.org/rss/releases.xml',
    'Netflix': 'https://netflixtechblog.com/feed',
    'Lyft': 'https://eng.lyft.com/feed',
    'Spotify': 'https://engineering.atspotify.com/rss',
    'Meta': 'https://engineering.fb.com/rss',
    'Airbnb': 'https://medium.com/feed/airbnb-engineering',
    'GitHub': 'https://github.blog/feed',
    'Stack Overflow': 'https://stackoverflow.blog/feed',
    'Slack': 'https://slack.engineering/feed',
    'DraftKings': 'https://medium.com/feed/draftkings-engineering',
    'FanDuel': 'https://medium.com/feed/fanduel-life/tagged/engineering',
    'Hacker News': 'https://hnrss.org/frontpage',
    'NPR': 'https://feeds.npr.org/1019/rss.xml',
    'Thomson Reuters': 'https://ir.thomsonreuters.com/rss/news-releases.xml?items=15',
    'Bloomberg Markets': 'https://feeds.bloomberg.com/markets/news.rss',
    'Bloomberg Politics': 'https://feeds.bloomberg.com/politics/news.rss',
    'Bloomberg Technology': 'https://feeds.bloomberg.com/technology/news.rss',
    'Bloomberg Wealth': 'https://feeds.bloomberg.com/wealth/news.rss',
    'FRED Blog': 'https://fredblog.stlouisfed.org/feed',
    'JMLR': 'https://www.jmlr.org/jmlr.xml',
    'NASA JPL': 'https://www.jpl.nasa.gov/feeds/news/',
    'NASA Image of the Day': 'https://www.nasa.gov/feeds/iotd-feed/',
    'NASA Technology': 'https://www.nasa.gov/technology/feed/',
    'Fed commercial paper rates': 'http://www.federalreserve.gov/feeds/Data/CP_RATES.xml',
    'Nate Silver': 'https://www.natesilver.net/feed',
}

@app.route('/full')
def full_rss():
    response = jsonify(iris.get_feeds(FEEDS))
    # Let Vercel's CDN answer repeat visits, refreshing every 15 minutes
    response.headers['Cache-Control'] = 'public, s-maxage=900, stale-while-revalidate=3600'
    return response
