import struct
import unittest
from server import other_player_markers

class Memory:
    def __init__(self): self.bytes = {}
    def put(self, address, data):
        for i, value in enumerate(data): self.bytes[address + i] = value
    def u64(self, address, value): self.put(address, struct.pack('<Q', value))
    def i32(self, address, value): self.put(address, struct.pack('<i', value))
    def string(self, address, text, buffer):
        data = (text + '\0').encode('utf-16le'); self.u64(address, buffer); self.i32(address + 8, len(text) + 1); self.put(buffer, data)
    def read(self, address, size):
        try: return bytes(self.bytes[address + i] for i in range(size))
        except KeyError: raise RuntimeError('Missing memory')
    def ptr(self, address):
        value = struct.unpack('<Q', self.read(address, 8))[0]
        if not value: raise RuntimeError('Null pointer')
        return value

class PlayerTests(unittest.TestCase):
    def build(self, second_pawn=False, local_name='local'):
        m=Memory(); world=0x10000; state=0x20000; helper=0x30000; pawn=0x40000; array=0x50000; records=0x60000
        m.u64(world+0x1b0,state);m.u64(state+0x368,helper);m.u64(pawn+0x6e0,0x70000);m.u64(state+0x2c0,array);m.i32(state+0x2c8,3)
        players=[(0x70000,1,local_name,0),(0x80000,2,'same',0x100000),(0x90000,3,'same',0x110000 if second_pawn else 0)]
        for ix,(ps,pid,name,character) in enumerate(players):
            m.u64(array+8*ix,ps);m.i32(ps+0x2ac,pid);m.put(ps+0x2b2,b'\x00');m.string(ps+0x348,name,0x200000+ix*0x1000);m.u64(ps+0x328,character)
            if character:
                root=character+0x8000;m.u64(character+0x6e0,ps);m.u64(character+0x1b8,root);m.put(root+0x140,struct.pack('<ddd',ix*1000.0,500.0,100.0))
        m.u64(helper+0x7b8,records);m.i32(helper+0x7c0,1);m.string(records+0x10,'same',0x230000);m.put(records+0x20,struct.pack('<7fB',9000,9000,1,1,1,1,90,0))
        return m,world,pawn
    def test_duplicate_name_never_assigns_ambiguous_marker(self):
        m,w,p=self.build();players=other_player_markers(m.read,m.ptr,w,p)
        self.assertEqual([v['id'] for v in players],['player:2','player:3'])
        self.assertEqual(players[0]['source'],'character');self.assertEqual(players[0]['x'],1000)
        self.assertEqual(players[1]['source'],'unavailable');self.assertIsNone(players[1]['x'])
    def test_two_replicated_players_have_distinct_positions(self):
        m,w,p=self.build(second_pawn=True);players=other_player_markers(m.read,m.ptr,w,p)
        self.assertEqual([v['x'] for v in players],[1000,2000]);self.assertTrue(all(v['source']=='character' for v in players))
    def test_unique_player_uses_map_marker_when_character_is_not_loaded(self):
        m,w,p=self.build();m.string(0x90000+0x348,'other',0x202000);m.string(0x60000+0x10,'other',0x230000)
        players=other_player_markers(m.read,m.ptr,w,p)
        self.assertEqual(players[1]['source'],'map_marker');self.assertEqual(players[1]['x'],9000)
    def test_wrong_character_owner_does_not_produce_a_position(self):
        m,w,p=self.build();m.u64(0x100000+0x6e0,0x90000)
        players=other_player_markers(m.read,m.ptr,w,p)
        self.assertEqual(players[0]['source'],'unavailable');self.assertIsNone(players[0]['x'])
    def test_local_player_is_excluded_by_identity_even_with_same_name(self):
        m,w,p=self.build(second_pawn=True,local_name='same');players=other_player_markers(m.read,m.ptr,w,p)
        self.assertEqual([v['id'] for v in players],['player:2','player:3'])

if __name__=='__main__': unittest.main()
