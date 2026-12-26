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
    'FRED gnews': 'https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=site:fredblog.stlouisfed.org',
    'FRED http': 'http://fredblog.stlouisfed.org/feed/',
    'FRED wpjson': 'https://fredblog.stlouisfed.org/?feed=rss2',
    'StL OnTheEconomy': 'https://www.stlouisfed.org/rss/page%20resources/publications/blog-entries',
    'Liberty Street': 'https://libertystreeteconomics.newyorkfed.org/feed/',
    'FEDS Notes': 'https://www.federalreserve.gov/feeds/feds_notes.xml',
    'SF Fed Letter': 'https://www.frbsf.org/research-and-insights/publications/economic-letter/feed/',
    'TR gnews': 'https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=site:thomsonreuters.com/en/press-releases',
    'TR gnews2': 'https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%22Thomson+Reuters%22+press+release+when:60d',
    'TR Institute': 'https://www.thomsonreuters.com/en-us/posts/feed/',
    'TR prn': 'https://www.prnewswire.com/rss/news-releases-list.rss?company=thomson-reuters',
    'TR press': 'https://www.thomsonreuters.com/en/press-releases.rss.xml',
    'BEA': 'https://apps.bea.gov/rss/rss.xml',
    'BLS': 'https://www.bls.gov/feed/bls_latest.rss',
    'Census': 'https://www.census.gov/economic-indicators/indicator.xml',
    'Fed releases': 'https://www.federalreserve.gov/feeds/press_all.xml',
    'BW gnews': 'https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=site:bloomberg.com/wealth',
    'CNBC Wealth': 'https://www.cnbc.com/id/10001054/device/rss/rss.html',
    'NYT Your Money': 'https://rss.nytimes.com/services/xml/rss/nyt/YourMoney.xml',
    'WSJ PF': 'https://feeds.content.dowjones.io/public/rss/RSSPersonalFinance',
}

@app.route('/full')
def full_rss():
    response = jsonify(iris.get_feeds(FEEDS))
    # Let Vercel's CDN answer repeat visits, refreshing every 15 minutes
    response.headers['Cache-Control'] = 'public, s-maxage=900, stale-while-revalidate=3600'
    return response
