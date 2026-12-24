-- Baba MCP 3. One whitelisted action or short guarded route per single-use request.
-- The menu adapter is a fixed installed plugin file, never a request path.
local base = "Data/Languages/baba_mcp/"
local last, frame, turns, wins, starts, undos = "", 0, 0, 0, 0, 0
local won = false
local last_frame, last_stamp, outcome = -100, "", ""
local actions = {up=true,down=true,left=true,right=true,idle=true,undo=true,enter=true}
local keys = {u="up",d="down",l="left",r="right",w="idle",z="undo"}
local queue, receipt, deferred, quiet_until = nil, nil, nil, 0
local max_route = 16
local menu_api
local function menus(refresh)
  if not menu_api or refresh then
    dofile("Data/Lua/baba_mcp/menu.lua")
    menu_api = assert(baba_mcp_menu)
  end
  return menu_api
end

local function stamp()
  local page = editor and editor.strings[MENU] or ""
  local cursor = ""
  if page ~= "ingame" and editor2 then
    cursor = table.concat({editor2.values[MENU_XPOS],editor2.values[MENU_YPOS],
                          editor2.strings[MENUOPTION] or ""},",")
  end
  return table.concat({starts,turns,undos,wins,generaldata.strings[WORLD],
                      generaldata.strings[CURRLEVEL],page,generaldata2.values[SAVESLOT],cursor}, ":")
end

local function field(v)
  if v == nil then return "" end
  return (tostring(v):gsub("[^%w _%.%-]", function(c)
    return string.format("%%%02X", string.byte(c))
  end))
end

local function snapshot(nonce)
  local rows = {}
  local function row(...)
    local t = {}
    for i = 1, select("#", ...) do t[i] = field(select(i, ...)) end
    rows[#rows+1] = table.concat(t, "|")
  end
  local g, v = generaldata.strings, generaldata.values
  local menu = editor and editor.strings[MENU] or ""
  row("B1", nonce, menu, g[WORLD], g[CURRLEVEL], g[LEVELNAME], roomsizex, roomsizey,
      turns, undos, starts, wins, won and 1 or 0, generaldata2.values[NOPLAYER],
      generaldata2.values[INPAUSEMENU], v[IGNORE], v[UPDATE], v[DELAY_INGAME],
      generaldata3.values[TRANSITIONGOING], generaldata5.values[AUTO_ON])
  row("V", 3, outcome, math.max(0,#(undobuffer or {})-1), g[LEVELNUMBER_NAME])
  row("S", generaldata2.values[SAVESLOT] + 1)
  row("C", max_route)
  if receipt then row("Q",receipt.sent,receipt.confirmed,receipt.reason,receipt.frames) end
  -- UI objects can disappear while a world unloads. Only counters are safe then.
  local stable = generaldata3.values[TRANSITIONGOING] == 0
  if stable and menu ~= "ingame" then
    local ok, msg = pcall(function() menus(false).read(row) end)
    if not ok then row("E",msg) end
  end
  if stable and menu == "ingame" and v[INEDITOR] == 0 then
    for _,u in ipairs(units or {}) do
      if not u.flags[DEAD] then
        local s, a = u.strings, u.values
        row("U", s[UNITNAME], a[XPOS], a[YPOS], a[DIR], a[ID], s[U_LEVELFILE], s[U_LEVELNAME], a[COMPLETED])
        if s[U_LEVELFILE] and s[U_LEVELFILE] ~= "" then
          row("L", s[U_LEVELFILE], a[VISUALLEVEL], a[VISUALSTYLE], u.visible and 1 or 0)
        end
      end
    end
    for _,r in ipairs(visualfeatures or {}) do
      local conds = {}
      for _,c in ipairs(r[2] or {}) do
        local args = table.concat(c[2] or {}, ",")
        conds[#conds+1] = c[1] .. (args == "" and "" or " " .. args)
      end
      row("R", r[1][1], r[1][2], r[1][3], table.concat(conds, " & "))
    end
    local layer = map[0]
    for y = 0,roomsizey-1 do
      for x = 0,roomsizex-1 do
        if layer:get_x(x,y) ~= 255 then row("B",x,y) end
      end
    end
  end
  row("END", nonce)
  return table.concat(rows,"~")
end

local function ready()
  local v = generaldata.values
  return editor and editor.strings[MENU] == "ingame" and v[INEDITOR] == 0
     and v[IGNORE] == 0 and v[UPDATE] == 0 and v[DELAY_INGAME] == 0
     and generaldata2.values[INPAUSEMENU] == 0 and generaldata3.values[TRANSITIONGOING] == 0
     and generaldata5.values[AUTO_ON] == 0 and not won
end

local function issue(action)
  if not actions[action] then return "unsupported" end
  if not ready() then return "busy" end
  if action == "enter" then
    if not vardata or not vardata.fixed or #(unitlists.cursor or {}) == 0 then return "not_map" end
    mapcursor_enter(vardata.fixed)
  elseif action == "undo" then
    if #undobuffer <= 1 then return "no_undo" end
    undo()
    code()
    MF_update()
  else
    command(action, 1)
  end
  return "sent"
end

local function reply(nonce)
  if generaldata3.values[TRANSITIONGOING] ~= 0 then
    deferred = nonce
    return
  end
  last_frame, last_stamp = frame, stamp()
  local ok, data = pcall(snapshot, nonce)
  if not ok then data = "ERR|" .. nonce .. "|" .. field(data) end
  local lang = generaldata.strings[LANG]
  if not lang or lang == "" then return end
  pcall(function()
    MF_setfile("lang","baba_mcp/state.ini")
    for i=1,#data,900 do
      MF_store("lang","snapshot","p" .. i, "X" .. data:sub(i,i+899) .. "X")
    end
    MF_store("lang","snapshot","done",nonce .. "-" .. #data)
  end)
  MF_setfile("lang","lang_" .. lang .. ".txt")
end

local function finish(q, reason)
  queue = nil
  receipt = {sent=q.sent,confirmed=q.confirmed,reason=reason,frames=frame-q.begin}
  reply(q.nonce)
end

-- Only one input per frame. Never start a second turn until the previous
-- turn's counters and the engine's readiness both agree.
local function advance(q)
  local win = wins ~= q.wins or won
  local changed = starts ~= q.starts or editor.strings[MENU] ~= "ingame" or
                  generaldata.strings[CURRLEVEL] ~= q.level or generaldata.strings[WORLD] ~= q.world or
                  generaldata2.values[SAVESLOT] ~= q.slot
  if q.sent > q.confirmed then
    local dt, du = turns-q.turns, undos-q.undos
    local undoing = q.last == "undo"
    local matched = (undoing and du == 1 and (dt == 0 or dt == 1)) or
                    (not undoing and du == 0 and dt == 1)
    if matched then
      q.confirmed = q.sent
      q.turns,q.undos = turns,undos
    elseif not win and not changed then
      if dt ~= 0 or du ~= 0 then return finish(q,"unexpected_input") end
      if frame-q.at > 45 then return finish(q,"unconfirmed") end
      return
    end
  elseif q.turns ~= turns or q.undos ~= undos then
    return finish(q,"unexpected_input")
  end
  if win then return finish(q,"win") end
  if changed then return finish(q,"scene_changed") end
  if generaldata5.values[AUTO_ON] ~= 0 then return finish(q,"auto_use_single_press") end
  if not ready() then
    if frame-q.at > 45 then return finish(q,"not_ready") end
    return
  end
  if generaldata2.values[NOPLAYER] ~= 0 and not q.no_player then return finish(q,"no_player") end
  if q.sent == #q.route then return finish(q,"complete") end
  local move = keys[q.route:sub(q.sent+1,q.sent+1)]
  if move ~= "undo" and generaldata2.values[NOPLAYER] ~= 0 then return finish(q,"no_player") end
  if move == "undo" and #undobuffer <= 1 then return finish(q,"engine_no_undo") end
  q.no_player = generaldata2.values[NOPLAYER] ~= 0
  q.sent,q.last,q.at = q.sent+1,move,frame
  local result = issue(move)
  if result ~= "sent" then
    q.sent = q.sent-1
    return finish(q,"engine_" .. result)
  end
end

local function play(nonce, action, file)
  if action:sub(1,4) == "menu" then
    if not editor or generaldata.values[INEDITOR] ~= 0 then return "busy" end
    return menus(true).act(action:sub(5))
  end
  local route = action:match("^seq([udlrwz]+)$")
  if route then
    if #route > max_route or not ready() or #(unitlists.cursor or {}) > 0 then return "busy" end
    queue = {nonce=nonce,file=file,route=route,sent=0,confirmed=0,begin=frame,at=frame,
             starts=starts,wins=wins,turns=turns,undos=undos,slot=generaldata2.values[SAVESLOT],
             world=generaldata.strings[WORLD], level=generaldata.strings[CURRLEVEL],
             no_player=generaldata2.values[NOPLAYER] ~= 0}
    return "sent"
  end
  return issue(action)
end

local busy = false
local function poll()
  if not MF_findfile(base .. "active") then
    queue, deferred = nil, nil
    return
  end
  local files = MF_filelist(base,"*.req")
  if #files ~= 1 then queue, deferred = nil, nil; return end
  local file = files[1]
  if queue and queue.file == file then return advance(queue) end
  queue = nil
  local nonce,action,previous = file:match("^(%x+)_([a-z]+)_(%x+)%.req$")
  if not nonce then nonce = file:match("^(%x+)%.req$") end
  if not nonce or #nonce ~= 32 then return end
  if deferred == nonce then deferred = nil; return reply(nonce) end
  deferred = nil
  if nonce == last then return end
  local valid = previous and previous == last and #previous == 32
    and frame-last_frame <= 150 and stamp() == last_stamp
  last, last_stamp, receipt = nonce, "", nil
  outcome = "observed"
  if action then
    outcome = "stale"
    if valid then
      local ok, res = pcall(play,nonce,action,file)
      outcome = ok and res or ("error: " .. tostring(res))
    end
  end
  if queue then return advance(queue) end
  reply(nonce)
end

if mod_hook_functions then
  local function hook(name, fn)
    if mod_hook_functions[name] then table.insert(mod_hook_functions[name],fn) end
  end
  hook("level_start", function() starts = starts + 1; won = false; quiet_until = frame + 4 end)
  hook("level_win", function() wins = wins + 1; won = true end)
  hook("turn_end", function() turns = turns + 1 end)
  hook("undoed_after", function() undos = undos + 1; won = false end)
  hook("always", function()
    frame = frame + 1
    if busy or generaldata3.values[TRANSITIONGOING] ~= 0 or frame < quiet_until then return end
    if queue or deferred or frame - last_frame < 90 or frame % 3 == 0 then
      busy = true
      local ok = pcall(poll)
      if not ok then queue, deferred = nil, nil end
      busy = false
    end
  end)
end
