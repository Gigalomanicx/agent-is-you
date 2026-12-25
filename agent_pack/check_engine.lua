-- Headless test boundary for the game's installed Lua scripts.
-- All writes, input, audio and rendering stay inside this test process.
local function noop() end
local function defaults(v)
  return setmetatable({}, {__index = function() return v end})
end

local objects, next_id = {}, 100
function MF_create(name)
  next_id = next_id + 1
  local obj = {className = name, fixed = next_id, x = 0, y = 0, values = defaults(0),
               strings = defaults(""), flags = defaults(false), visible = true}
  obj.values[ID] = -1
  objects[next_id] = obj
  return next_id
end
mmf = {newObject = function(id) return assert(objects[id], "unknown id " .. tostring(id)) end}
function MF_cleanremove(id) objects[id] = nil end
function MF_remove(id) mmf.newObject(id).flags[DEAD] = true end
TileMap = {new = function()
  return {[0] = {get_x = function(_,x,y)
    if x <= 0 or x >= roomsizex-1 or y <= 0 or y >= roomsizey-1 then return 0 end
    return 255
  end}}
end}
function MF_parsestring(s)
  local result = {}
  for part in string.gmatch(s, "[^,]+") do table.insert(result, part) end
  return result
end
function MF_read(scope, section, key)
  if scope == "level" and metadata[section] then
    return metadata[section][key] or ""
  end
  return ""
end
function MF_alert(message) error(message) end
function MF_win() won = true end
function MF_changesprite(id, name, root)
  loaded_sprites[mmf.newObject(id).className] = {name, root}
end
function MF_setcolour(id, a, b)
  mmf.newObject(id).test_colour = {a,b}
end
function MF_getcolour(id)
  local c = mmf.newObject(id).test_colour or {0,3}
  return c[1], c[2]
end
MF_store, MF_restoredefaults, MF_animframe = noop, noop, noop
MF_defaultcolour, MF_setbackcolour, MF_cleandecors = noop, noop, noop
MF_effectcreate, MF_particles_for_unit = MF_create, noop
MF_update, MF_particles, MF_removeblockeffect = noop, noop, noop
MF_playsound, MF_playsound_freq, MF_loop = noop, noop, noop

function start_test(width, height)
  loaded_sprites = {}
  won = false
  init(0, width, height, 24, 0, 0, MF_create("general"), MF_create("general2"),
       MF_create("general3"), MF_create("general4"), MF_create("general5"),
       MF_create("sprites"), MF_create("vars"), width*24, height*24)
  setupmenu(MF_create("editor"), MF_create("editor2"), MF_create("editor3"),
            MF_create("editor4"), MF_create("selector"), MF_create("placer"))
  generaldata.strings[WORLD] = "levels"
  generaldata.strings[BASEWORLD] = "baba"
  worldinit()
  loadcurrobjlist()
  for slot in string.gmatch(metadata.tiles.changed, "%w+") do
    local id = MF_create(slot)
    addchange(id)
    MF_cleanremove(id)
  end
  handleobjectchanges()
  createobjectpalette()
  newundo()
end

function place_test(tx, ty, x, y, direction)
  local id = MF_create(loadtile(tx, ty))
  local obj = mmf.newObject(id)
  obj.values[XPOS], obj.values[YPOS], obj.values[DIR] = x, y, direction
  addunit(id, false, true)
end

function tick_test(key)
  if key then
    newundo()
    command(key)
  else
    code()
    statusblock()
  end
  block()
  assert(not destroylevel_check)
  return won
end


function check_editor()
  -- Exercise both the global search and the compact palette saved in the level.
  for id=6801,6859,2 do
    local name = editor_objlist[id].name
    editor_objects_build(name, {})
    local hits = 0
    for _, result in ipairs(editor_objects) do
      if result.objlistid == id or result.objlistid == id+1 then hits = hits+1 end
    end
    assert(hits == 2, "unpaired search result for " .. name)
  end
  editor2.values[OBJLISTTYPE] = 1
  editor_objects_build("", {})
  assert(#editor_objects == #editor_currobjlist)
  for _, obj in ipairs(editor_currobjlist) do
    assert(editor_objlist[obj.id].name == obj.name)
    assert(loadtile(tonumber(obj.tile[1]), tonumber(obj.tile[2])) == obj.object)
    if obj.pair then
      local other = editor_currobjlist[obj.pair]
      assert(obj.name == "text_" .. other.name or other.name == "text_" .. obj.name)
    end
  end

  editor2.values[OBJLISTTYPE] = 0
  clearobjlist()
  -- Starting with the word must work as well as starting with the object.
  for _, name in ipairs({"gpt", "text_claude", "blossom", "text_burst"}) do
    local id = editor_currobjlist_add(editor_objlist_reference[name], false)
    local item = editor_currobjlist[id]
    assert(item.name == name and editor_currobjlist[item.pair].pair == id)
  end
  assert(#editor_currobjlist == 8)
end
