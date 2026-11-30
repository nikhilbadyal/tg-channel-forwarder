import time as tm
from app.database import db
from .test import parse_buttons

STATUS = {}

class STS:
    def __init__(self, id):
        self.id = id
        self.data = STATUS
    
    def verify(self):
        return self.data.get(self.id)
    
    def store(self, From, to,  skip, limit, continuous=False):
        self.data[self.id] = {
            "FROM": From,
            'TO': to,
            'total_files': 0,
            'skip': skip,
            'next_id': skip,
            'session_start_fetched': skip,
            'limit': limit,
            'fetched': skip,
            'filtered': 0,
            'deleted': 0,
            'duplicate': 0,
            'total': limit,
            'start': 0,
            'continuous': continuous,
        }
        self.get(full=True)
        return STS(self.id)

    def restore(self, cp: dict):
        """Hydrate an STS state entry from a MongoDB checkpoint document."""
        fetched = int(cp.get('fetched', cp.get('skip', 0)))
        self.data[self.id] = {
            "FROM": cp['from_chat'],
            'TO': cp['to_chat'],
            'total_files': int(cp.get('total_files', 0)),
            'skip': int(cp.get('skip', 0)),
            'next_id': int(cp.get('next_id', cp.get('skip', 0))),
            'session_start_fetched': fetched,
            'limit': int(cp.get('limit', 0)),
            'fetched': fetched,
            'filtered': int(cp.get('filtered', 0)),
            'deleted': int(cp.get('deleted', 0)),
            'duplicate': int(cp.get('duplicate', 0)),
            'total': int(cp.get('limit', 0)),
            'start': tm.time(),
            'continuous': bool(cp.get('continuous', False)),
        }
        self.get(full=True)
        return STS(self.id)

    def to_checkpoint(self, user_id: int) -> dict:
        """Serialize current progress fields into a MongoDB-storable checkpoint document."""
        vals = self.data.get(self.id, {})
        return {
            "user_id": int(user_id),
            "from_chat": vals.get("FROM"),
            "to_chat": vals.get("TO"),
            "next_id": int(vals.get("next_id", vals.get("skip", 0))),
            "limit": int(vals.get("limit", 0)),
            "skip": int(vals.get("skip", 0)),
            "continuous": bool(vals.get("continuous", False)),
            "fetched": int(vals.get("fetched", 0)),
            "total_files": int(vals.get("total_files", 0)),
            "duplicate": int(vals.get("duplicate", 0)),
            "filtered": int(vals.get("filtered", 0)),
            "deleted": int(vals.get("deleted", 0)),
            "updated_at": tm.time(),
        }
        
    def get(self, value=None, full=False):
        values = self.data.get(self.id)
        if not full:
           return values.get(value)
        for k, v in values.items():
            setattr(self, k, v)
        return self

    def add(self, key=None, value=1, time=False):
        if time:
          return self.data[self.id].update({'start': tm.time()})
        self.data[self.id].update({key: self.get(key) + value}) 
    
    def divide(self, no, by):
       by = 1 if int(by) == 0 else by 
       return int(no) / by 
    
    async def get_data(self, user_id):
        bot = await db.get_bot(user_id)
        k, filters = self, await db.get_filters(user_id)
        size, configs = None, await db.get_configs(user_id)
        # Pass target chat ID for duplicate tracking in local MongoDB when enabled
        duplicate = self.TO if configs['duplicate'] else False
        button = parse_buttons(configs['button'] if configs['button'] else '')
        if configs['file_size'] != 0:
            size = [configs['file_size'], configs['size_limit']]
        return bot, configs['caption'], configs['forward_tag'], {'chat_id': k.FROM, 'limit': k.limit, 'offset': k.skip, 'filters': filters,
                'keywords': configs['keywords'], 'media_size': size, 'extensions': configs['extension'], 'skip_duplicate': duplicate,
                'metadata_caption': configs.get('metadata_caption', True)}, configs['protect'], button
