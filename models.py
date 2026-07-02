# --- OOP PILLAR: INHERITANCE, ENCAPSULATION & POLYMORPHISM ---

class Media:
    """Base class demonstrating encapsulation and inheritance for all video media."""
    def __init__(self, media_id, title, genres, overview, poster_path, vote_average, release_date):
        self.id = int(media_id)
        self.title = title
        self.genres = genres  # List of genre names/strings
        self.overview = overview
        self.poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else "https://via.placeholder.com/500x750?text=No+Poster"
        self.rating = vote_average
        self.release_date = release_date
        self.cast = []       # List of dicts: {'name': ..., 'character': ..., 'profile': ...}
        self.director = ""

    def get_type(self):
        return "Media"


class Movie(Media):
    """Child class inheriting from Media specifically fine-tuned for Movies."""
    def __init__(self, media_id, title, genres, overview, poster_path, vote_average, release_date, runtime=None):
        super().__init__(media_id, title, genres, overview, poster_path, vote_average, release_date)
        self.runtime = runtime

    def get_type(self):
        return "movie"


class Series(Media):
    """Child class inheriting from Media specifically fine-tuned for TV/Web Series."""
    def __init__(self, media_id, title, genres, overview, poster_path, vote_average, first_air_date, episode_count=None):
        # Maps title/air date to common attributes
        super().__init__(media_id, title, genres, overview, poster_path, vote_average, first_air_date)
        self.episode_count = episode_count

    def get_type(self):
        return "tv"


# --- OOP PILLAR: POLYMORPHISM (Strategy Pattern Framework) ---
class RecommenderStrategy:
    """Polymorphic Interface for Recommendation Engines."""
    def recommend(self, user_profile, database_api, media_type="movie", extra_params=None):
        pass


class ContentBasedRecommender(RecommenderStrategy):
    """Recommends movies/series based on explicit metadata similarities."""
    def recommend(self, user_profile, database_api, media_type="movie", extra_params=None):
        history_list = user_profile.movie_history if media_type == "movie" else user_profile.series_history
        if not history_list:
            return database_api.get_trending(media_type)
        
        last_media_id = history_list[-1]
        return database_api.get_similar(last_media_id, media_type)


class CollaborativeRecommender(RecommenderStrategy):
    """Suggests media items by cross-examining community match histories."""
    def recommend(self, user_profile, database_api, media_type="movie", all_users=None):
        if not all_users:
            return database_api.get_trending(media_type)

        user_history = user_profile.movie_history if media_type == "movie" else user_profile.series_history
        if not user_history:
            return database_api.get_trending(media_type)

        recommendations = []
        for peer in all_users:
            if peer.username == user_profile.username:
                continue
            peer_history = peer.movie_history if media_type == "movie" else peer.series_history
            
            overlap = set(user_history).intersection(set(peer_history))
            if overlap:
                unique_to_peer = set(peer_history) - set(user_history)
                for m_id in unique_to_peer:
                    if m_id not in recommendations:
                        recommendations.append(m_id)
        
        if not recommendations:
            return database_api.get_trending(media_type)
            
        return [database_api.get_details(m_id, media_type) for m_id in recommendations[:8]]


class AdvancedDiscoverRecommender(RecommenderStrategy):
    """Handles deep slicing across explicit genres, actors, or directors."""
    def recommend(self, user_profile, database_api, media_type="movie", extra_params=None):
        if not extra_params:
            return database_api.get_trending(media_type)
            
        genre_id = extra_params.get('genre_id')
        person_query = extra_params.get('person_name')
        
        person_id = None
        if person_query:
            person_id = database_api.search_person_id(person_query)
            
        return database_api.discover_media(media_type, genre_id, person_id)


# --- USER PROFILE & CONFIG MANAGER ---
class UserProfile:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.movie_watchlist = []
        self.series_watchlist = []
        self.movie_favorites = []
        self.series_favorites = []
        self.movie_history = []
        self.series_history = []

    def add_to_history(self, media_id, media_type):
        if media_type == "movie":
            if media_id not in self.movie_history: self.movie_history.append(int(media_id))
        else:
            if media_id not in self.series_history: self.series_history.append(int(media_id))