import praw
import psaw
import pandas as pd
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import re
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

# Ensure necessary NLTK data is available
try:
    nltk.data.find('sentiment/vader_lexicon')
except LookupError:
    nltk.download('vader_lexicon')

# Reddit API credentials (replace with your actual credentials)
CLIENT_ID = "YOUR_CLIENT_ID"
CLIENT_SECRET = "YOUR_CLIENT_SECRET"
USER_AGENT = "EchoPulse Trend Analysis (by /u/your_username)"

# Initialize Reddit API
reddit = praw.Reddit(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    user_agent=USER_AGENT,
)

# Initialize Pushshift API wrapper
api = psaw.PushshiftAPI(reddit)

# Define subreddit and search terms
SUBREDDIT = "politics"
SEARCH_TERMS = ["inflation", "climate change", "healthcare"]

# Define time period for analysis (last 7 days)
END_EPOCH = int(datetime.now().timestamp())
START_EPOCH = int((datetime.now() - timedelta(days=7)).timestamp())

# Initialize sentiment analyzer
analyzer = SentimentIntensityAnalyzer()

def clean_text(text):
    text = re.sub(r'http\S+', '', text)  # Remove URLs
    text = re.sub(r'[^a-zA-Z\s]', '', text)  # Remove punctuation and numbers
    text = text.lower()  # Convert to lowercase
    return text

def analyze_sentiment(text):
    cleaned_text = clean_text(text)
    scores = analyzer.polarity_scores(cleaned_text)
    return scores['compound']

def fetch_data(subreddit, search_term, start_epoch, end_epoch):
    submissions = api.search_submissions(
        subreddit=subreddit,
        q=search_term,
        after=start_epoch,
        before=end_epoch,
        limit=100 # Reduced limit for demonstration
    )
    return list(submissions)

def process_data(submissions):
    data = []
    for submission in submissions:
        sentiment_score = analyze_sentiment(submission.title + " " + submission.selftext)
        data.append({
            'title': submission.title,
            'text': submission.selftext,
            'score': submission.score,
            'num_comments': submission.num_comments,
            'created_utc': datetime.fromtimestamp(submission.created_utc),
            'sentiment': sentiment_score
        })
    return pd.DataFrame(data)

def analyze_trends(df):
    if df.empty:
        return None

    # Group by date and calculate average sentiment
    df['date'] = df['created_utc'].dt.date
    daily_sentiment = df.groupby('date')['sentiment'].mean()

    # Identify potential controversies (large sentiment swings)
    sentiment_change = daily_sentiment.diff().abs().dropna()
    controversial_dates = sentiment_change[sentiment_change > sentiment_change.quantile(0.75)].index.tolist() # Top 25% of changes

    return daily_sentiment, controversial_dates

def visualize_data(daily_sentiment, search_term):
    if daily_sentiment is None:
        print(f"No data to visualize for {search_term}")
        return

    plt.figure(figsize=(10, 6))
    plt.plot(daily_sentiment.index, daily_sentiment.values, marker='o')
    plt.title(f"Daily Sentiment for '{search_term}' on r/{SUBREDDIT}")
    plt.xlabel("Date")
    plt.ylabel("Average Sentiment Score")
    plt.xticks(rotation=45)
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{search_term.replace(' ', '_')}_sentiment.png") # Save the plot
    plt.show()

# Main execution
if __name__ == "__main__":
    for term in SEARCH_TERMS:
        print(f"Analyzing '{term}' on r/{SUBREDDIT}...")
        submissions = fetch_data(SUBREDDIT, term, START_EPOCH, END_EPOCH)
        df = process_data(submissions)

        if not df.empty:
            daily_sentiment, controversial_dates = analyze_trends(df)
            if daily_sentiment is not None:
                print(f"Controversial dates for '{term}': {controversial_dates}")
                visualize_data(daily_sentiment, term)
            else:
                print(f"No significant sentiment trends found for '{term}'.")
        else:
            print(f"No submissions found for '{term}'.")