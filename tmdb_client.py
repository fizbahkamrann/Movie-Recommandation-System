import requests

class TMDBClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.themoviedb.org/3"

    def _parse_data(self, results, media_type):
        from models import Movie, Series
        media_list = []
        for item in results:
            if media_type == "movie":
                media_list.append(Movie(
                    media_id=item.get('id'),
                    title=item.get('title'),
                    genres=item.get('genre_ids', []),
                    overview=item.get('overview'),
                    poster_path=item.get('poster_path'),
                    vote_average=item.get('vote_average'),
                    release_date=item.get('release_date', 'N/A')
                ))
            else:
                media_list.append(Series(
                    media_id=item.get('id'),
                    title=item.get('name'), # TV uses 'name' instead of 'title'
                    genres=item.get('genre_ids', []),
                    overview=item.get('overview'),
                    poster_path=item.get('poster_path'),
                    vote_average=item.get('vote_average'),
                    first_air_date=item.get('first_air_date', 'N/A')
                ))
        return media_list

    def get_details(self, media_id, media_type):
        from models import Movie, Series
        url = f"{self.base_url}/{media_type}/{media_id}?api_key={self.api_key}&append_to_response=credits"
        res = requests.get(url).json()
        
        title = res.get('title') if media_type == "movie" else res.get('name')
        date = res.get('release_date') if media_type == "movie" else res.get('first_air_date')
        
        genres = [g['name'] for g in res.get('genres', [])]
        
        if media_type == "movie":
            obj = Movie(res.get('id'), title, genres, res.get('overview'), res.get('poster_path'), res.get('vote_average'), date)
        else:
            obj = Series(res.get('id'), title, genres, res.get('overview'), res.get('poster_path'), res.get('vote_average'), date)
            
        # Parse Credits/Cast
        credits = res.get('credits', {})
        cast_list = credits.get('cast', [])[:5] # Get top 5 actors
        obj.cast = [{'name': c.get('name'), 'character': c.get('character'), 'profile': c.get('profile_path')} for c in cast_list]
        
        # Parse Director / Creator
        if media_type == "movie":
            crew = credits.get('crew', [])
            directors = [crew_member['name'] for crew_member in crew if crew_member['job'] == 'Director']
            obj.director = directors[0] if directors else "Unknown Director"
        else:
            creators = res.get('created_by', [])
            obj.director = creators[0]['name'] if creators else "Unknown Creator"
            
        return obj

    def search_media(self, query, media_type="movie"):
        url = f"{self.base_url}/search/{media_type}?api_key={self.api_key}&query={query}"
        response = requests.get(url).json()
        return self._parse_data(response.get('results', []), media_type)[:8]

    def search_person_id(self, name):
        url = f"{self.base_url}/search/person?api_key={self.api_key}&query={name}"
        res = requests.get(url).json()
        results = res.get('results', [])
        return results[0]['id'] if results else None

    def get_trending(self, media_type="movie"):
        url = f"{self.base_url}/trending/{media_type}/week?api_key={self.api_key}"
        response = requests.get(url).json()
        return self._parse_data(response.get('results', []), media_type)[:8]

    def get_similar(self, media_id, media_type="movie"):
        url = f"{self.base_url}/{media_type}/{media_id}/similar?api_key={self.api_key}"
        response = requests.get(url).json()
        return self._parse_data(response.get('results', []), media_type)[:8]

    def discover_media(self, media_type, genre_id=None, person_id=None):
        url = f"{self.base_url}/discover/{media_type}?api_key={self.api_key}&sort_by=popularity.desc"
        
        if genre_id:
            url += f"&with_genres={genre_id}"
            
        if person_id:
            # Using with_people handles both cast (actors) and crew (directors) seamlessly in TMDB
            url += f"&with_people={person_id}"
                
        response = requests.get(url).json()
        return self._parse_data(response.get('results', []), media_type)[:8]

    def get_trailer_url(self, media_id, media_type="movie"):
        url = f"{self.base_url}/{media_type}/{media_id}/videos?api_key={self.api_key}"
        response = requests.get(url).json()
        for video in response.get('results', []):
            if video['site'] == 'YouTube' and video['type'] == 'Trailer':
                return f"https://www.youtube.com/watch?v={video['key']}"
        return "#"