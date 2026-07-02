from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from tmdb_client import TMDBClient
from models import UserProfile, ContentBasedRecommender, CollaborativeRecommender, AdvancedDiscoverRecommender

app = Flask(__name__)
app.secret_key = "super_secure_recommender_key"

TMDB_API_KEY = "a46f759a4855ea89d314fbc32d704042"
tmdb = TMDBClient(TMDB_API_KEY)

# Native Runtime Database Storage Simulation
users_db = {
    "admin": UserProfile("admin", "password123"),
    "guest": UserProfile("guest", "guest")
}
# Seed dummy collaborative data for testing
users_db["guest"].movie_history = [27205, 157336]

# Comprehensive Genre Reference IDs Lookup table
MOVIE_GENRES = {
    "Action": 28, "Adventure": 12, "Comedy": 35, "Crime": 80, 
    "Drama": 18, "Horror": 27, "Mystery": 9648, "Sci-Fi": 878, "Thriller": 53
}
SERIES_GENRES = {
    "Action & Adventure": 10759, "Comedy": 35, "Crime": 80, 
    "Drama": 18, "Mystery": 9648, "Sci-Fi & Fantasy": 10765
}

def get_current_user():
    if "username" in session and session["username"] in users_db:
        return users_db[session["username"]]
    return None

@app.route('/')
def index():
    user = get_current_user()
    if not user: 
        return redirect(url_for('login'))
    
    media_type = request.args.get('type', 'movie')  # 'movie' or 'tv'
    filter_type = request.args.get('filter', 'content')
    selected_genre = request.args.get('genre', '')
    person_search = request.args.get('person', '')

    genres_source = MOVIE_GENRES if media_type == 'movie' else SERIES_GENRES

    # Resolve Recommendation Strategy Polymorphically
    if selected_genre or person_search:
        engine = AdvancedDiscoverRecommender()
        g_id = genres_source.get(selected_genre)
        extra = {'genre_id': g_id, 'person_name': person_search}
        recommendations = engine.recommend(user, tmdb, media_type, extra)
    elif filter_type == 'collaborative':
        engine = CollaborativeRecommender()
        recommendations = engine.recommend(user, tmdb, media_type, all_users=list(users_db.values()))
    else:
        engine = ContentBasedRecommender()
        recommendations = engine.recommend(user, tmdb, media_type)

    trending = tmdb.get_trending(media_type)
    return render_template('index.html', user=user, recommendations=recommendations, trending=trending, 
                           media_type=media_type, filter_type=filter_type, genres=genres_source,
                           selected_genre=selected_genre, person_search=person_search)

@app.route('/media/<media_type>/<int:media_id>')
def details(media_type, media_id):
    user = get_current_user()
    if not user: 
        return redirect(url_for('login'))
        
    media_item = tmdb.get_details(media_id, media_type)
    
    # Passing user=user fixes the 'user is undefined' template breakdown
    return render_template('details.html', item=media_item, media_type=media_type, user=user)

@app.route('/search-api')
def search_api():
    query = request.args.get('q', '')
    m_type = request.args.get('type', 'movie')
    if len(query) < 2: 
        return jsonify([])
    results = tmdb.search_media(query, m_type)
    return jsonify([{'id': m.id, 'title': m.title, 'poster': m.poster_url} for m in results])

@app.route('/action/<media_type>/<int:media_id>/<action_type>')
def user_action(media_type, media_id, action_type):
    user = get_current_user()
    if not user: 
        return redirect(url_for('login'))
    item = tmdb.get_details(media_id, media_type)

    if action_type == 'watch':
        user.add_to_history(media_id, media_type)
        return redirect(tmdb.get_trailer_url(media_id, media_type))
    
    # Structural Lists Router Operations
    target_watchlist = user.movie_watchlist if media_type == 'movie' else user.series_watchlist
    target_favorites = user.movie_favorites if media_type == 'movie' else user.series_favorites

    if action_type == 'watchlist' and not any(m.id == media_id for m in target_watchlist):
        target_watchlist.append(item)
    elif action_type == 'favorite' and not any(m.id == media_id for m in target_favorites):
        target_favorites.append(item)

    return redirect(url_for('index', type=media_type))

@app.route('/dashboard')
def dashboard():
    user = get_current_user()
    if not user: 
        return redirect(url_for('login'))
        
    # Build dynamic aggregation data dictionary for Chart processing
    genre_counts = {}
    
    # Process movie watchlist genres safely
    for movie in user.movie_watchlist:
        genres = getattr(movie, 'genres', [])
        for g in genres:
            genre_counts[g] = genre_counts.get(g, 0) + 1
            
    # Process series watchlist genres safely
    for series in user.series_watchlist:
        genres = getattr(series, 'genres', [])
        for g in genres:
            genre_counts[g] = genre_counts.get(g, 0) + 1

    # Fallback default values so the chart renders nicely even on a blank profile
    if not genre_counts:
        genre_counts = {"No Data Yet": 0}

    # Pass genre_stats down so dashboard.html can read it for Chart.js!
    return render_template('dashboard.html', user=user, genre_stats=genre_counts)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            return render_template('login.html', error="Fields cannot be blank.")

        # Scenario 1: User already exists in our runtime database
        if username in users_db:
            if users_db[username].password == password:
                session['username'] = username
                return redirect(url_for('index'))
            else:
                # Scenario 2: Existing user enters a wrong password
                return render_template('login.html', error="Invalid validation credentials.")
        
        # Scenario 3: Brand new username! Automatically sign them up and log them in
        else:
            new_profile = UserProfile(username, password)
            users_db[username] = new_profile  # Add them to our dynamic runtime user list
            session['username'] = username
            return redirect(url_for('index'))

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True,port=5001)