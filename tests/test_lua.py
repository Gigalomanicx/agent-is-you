"""Exercise the real Lua adapter with a minimal native-API test double (no puzzle logic)."""

import unittest

try:
    from lupa import LuaRuntime
except ImportError:
    LuaRuntime = None

from agent_is_you import bridge

HARNESS = """
local keys = "CURRLEVEL MENU WORLD LEVELNAME LEVELNUMBER_NAME LANG SAVESLOT MENU_XPOS MENU_YPOS MENUOPTION "..
  "NOPLAYER INPAUSEMENU IGNORE UPDATE DELAY_INGAME TRANSITIONGOING AUTO_ON INEDITOR DEAD UNITNAME XPOS YPOS "..
  "DIR ID U_LEVELFILE U_LEVELNAME COMPLETED MENU_XOFFSET MENU_YOFFSET BUTTONID BUTTONFUNC BUTTON_DISABLED "..
  "BUTTON_PRESSED BUILD INMENU MENU_XDIM MENU_YDIM"
for s in keys:gmatch("%S+") do _G[s]=s end
function obj()
  return {values=setmetatable({},{__index=function() return 0 end}),
          strings=setmetatable({},{__index=function() return "" end}),flags={}}
end
generaldata, generaldata2, generaldata3, generaldata4, generaldata5, editor, editor2 = obj(),obj(),obj(),obj(),obj(),obj(),obj()
local g=generaldata.strings
g[WORLD],g[CURRLEVEL],g[LANG],g[LEVELNAME]="test","1level","en","Test"
editor.strings[MENU]="ingame"
mod_hook_functions={level_start={}, level_win={}, turn_end={}, undoed_after={},always={}}
function emit(name)
  for _,f in ipairs(mod_hook_functions[name]) do f() end
end
unitlists={}
local u=obj()
u.strings[UNITNAME]="test"
units={u}
map={[0]={get_x=function() return 255 end}}
roomsizex,roomsizey=3,3
undobuffer={{}}
count,files,active,output,accesses=0,{},false,{},0
function MF_findfile() accesses=accesses+1;return active end
function MF_filelist() return files end
function MF_setfile(kind,val) lang=val end
function MF_store(kind,section,key,val) output[key]=val end
function MF_update() end
function code() end
function command(action)
  count=count+1
  if not lose_ack then pending="turn" end
  table.insert(undobuffer,{})
end
function undo()
  count=count+1
  pending="undo"
  table.remove(undobuffer)
end
function tick()
  if pending then
    if pending=="undo" then emit("undoed_after") end
    emit("turn_end")
    if count==win_at then emit("level_win") end
    if count==lost_at then generaldata2.values[NOPLAYER]=1 end
    pending=nil
  end
  emit("always")
end
"""


@unittest.skipIf(LuaRuntime is None, "Install lupa for native adapter tests")
class TestAdapter(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime()
        self.lua.execute(HARNESS)
        self.lua.execute(bridge.SOURCE.read_bytes())
        self.g = self.lua.globals()
        self.state = self.run_request("a" * 32)

    def run_request(self, nonce, action="", old="a" * 32):
        name = nonce + (f"_{action}_{old}" if action else "") + ".req"
        self.g.active = True
        self.g.files = self.lua.table_from([name])
        for _ in range(100):
            self.g.tick()
            ack = bridge.unpack("\n".join(f"{k}={v}" for k, v in self.g.output.items()), nonce)
            if ack:
                return bridge.parse(ack)
        self.fail(f"No acknowledgement for {name}")

    def test_batch(self):
        state = self.run_request("b" * 32, "seqrrzz")
        self.assertEqual(
            state["route_receipt"], dict(sent=4, confirmed=4, stop="complete", frames=4)
        )
        self.assertEqual(state["undo_depth"], 0)
        self.assertEqual(state["undos"], 2)
        self.assertEqual(self.g.lang, "lang_en.txt")
        for _ in range(20):
            self.g.tick()
        self.assertEqual(self.g.count, 4)
        self.assertEqual(self.run_request("c" * 32, "seqrr")["action_status"], "stale")
        self.assertEqual(self.g.count, 4)

    def test_transition_silence(self):
        self.lua.execute("generaldata3.values[TRANSITIONGOING]=1")
        n = self.g.accesses
        for _ in range(5):
            self.g.tick()
        self.assertEqual(n, self.g.accesses)
        self.lua.execute("generaldata3.values[TRANSITIONGOING]=0; emit('level_start')")
        self.assertEqual(self.run_request("b" * 32, "seqrr")["action_status"], "stale")

    def test_early_stop(self):
        self.g.win_at = 2
        state = self.run_request("b" * 32, "seqlrlrl")
        self.assertEqual(state["route_receipt"]["stop"], "win")
        self.assertEqual((self.g.count, state["wins"]), (2, 1))

    def test_missing_turn(self):
        self.g.lose_ack = True
        state = self.run_request("b" * 32, "seqrrr")
        self.assertEqual(state["route_receipt"]["stop"], "unconfirmed")
        self.assertEqual(self.g.count, 1)

    def test_no_player(self):
        self.g.lost_at = 1
        state = self.run_request("b" * 32, "seqlrr")
        self.assertEqual(state["route_receipt"]["stop"], "no_player")
        self.assertEqual(self.g.count, 1)

    def test_cancel_file(self):
        self.g.files = self.lua.table_from(["b" * 32 + "_seqrrr_" + "a" * 32 + ".req"])
        self.g.tick()
        self.g.active = False
        for _ in range(10):
            self.g.tick()
        self.assertEqual(self.g.count, 1)
        self.assertEqual(self.run_request("c" * 32)["turns"], 1)

    def test_root_recovery_only_on_an_interrupted_first_clear(self):
        self.lua.execute(bridge.SOURCE.with_name("menu.lua").read_bytes())
        self.lua.execute(
            """
          BASEWORLD="BASEWORLD"
          local g=generaldata.strings
          g[WORLD],g[BASEWORLD],g[CURRLEVEL]="baba","baba","root"
          unitlists.cursor={1}
          leveltree,leveltree_id={},{}
          version,stored,completed="483","","2"
          function MF_getversion() return version end
          function MF_read(kind,section,key)
            local values={start="root",firstlevel="first",first=completed,
                          leveltree=stored,mapid="map"}
            return values[key]
          end
          function getlevelid() return "root-id" end
          function rebuildleveltree(tree,ids)
            assert(tree[1]=="root" and ids[1]=="root-id")
            leveltree,leveltree_id=tree,ids
            count=count+1
          end
        """
        )
        act = self.g.baba_mcp_menu.act
        self.assertEqual(act("ensuremap"), "not_applicable")
        self.g.completed = "3"
        self.g.stored = "existing"
        self.assertEqual(act("ensuremap"), "not_applicable")
        self.g.stored = ""
        self.g.version = "484"
        self.assertEqual(act("ensuremap"), "not_applicable")
        self.g.version = "483"
        self.assertEqual(act("ensuremap"), "restored")
        self.assertEqual(act("ensuremap"), "present")
        self.assertEqual(self.g.count, 1)

    def test_native_buttons(self):
        self.lua.execute(bridge.SOURCE.with_name("menu.lua").read_bytes())
        self.lua.execute(
            """
          editor.strings[MENU]="start_new"
          generaldata2.values[INMENU]=1
          menu={"start_new","main"}
          menufuncs={start_new={button="group",structure={{{{"1,baba"}},{{"remove"}}}}}}
          buttons={}
          for i,key in ipairs({"1,baba","remove"}) do
            local b=obj()
            b.strings[BUTTONID],b.strings[BUTTONFUNC]="group",key
            b.visible,b.fixed=true,i
            buttons[key]=b
          end
          function MF_getversion() return "483" end
          function MF_getbutton(id) return {id} end
          mmf={newObject=function(id) return buttons[id] end}
          function MF_loop(name,count)
            assert(name=="buttonpress" and count==1)
            target=generaldata4.values[12]
          end
        """
        )
        act = self.g.baba_mcp_menu.act
        self.assertEqual(act("down"), "sent")
        self.assertEqual(act("confirm"), "not_allowed")
        self.assertEqual(act("remove"), "not_allowed")
        self.assertIsNone(self.g.target)
        self.lua.execute('buttons["1,baba"].values[BUTTON_DISABLED]=1')
        self.assertEqual(act("baba"), "disabled")
        self.lua.execute('buttons["1,baba"].values[BUTTON_DISABLED]=0')
        self.assertEqual(act("baba"), "sent")
        self.assertEqual(self.g.target, 1)
        self.lua.execute('menu={"intro"};editor.strings[MENU]=""')
        self.assertEqual(act("confirm"), "splash")
