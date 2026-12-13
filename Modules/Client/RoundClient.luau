--!strict
--[[
    RoundClient: draws the round from workspace attributes (RoundNo / RoundState / RoundEnds, server time)
    and RoundEvent pushes (Score, Results) into Store values for the HUD:
      sRoundTimer  "ROUND 3 · 6:42"        sRoundScore "#2 OF 7 · 420 PTS"
      bFinalPush   last minute (double points)
      tRoundResults the last results payload while the results screen is up ({} otherwise)
      sRoundNext   "NEXT ROUND IN 12"
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ModuleUtil = require(ReplicatedStorage.Shared.ModuleUtil)
local Remote = require(ReplicatedStorage.BCDKShared.Remote)
local RoundConfig = require(ReplicatedStorage.Config.RoundConfig)
local Store = require(ReplicatedStorage.BCDKClient.LMGui.Store)
local Fusion = require(ReplicatedStorage.Packages.fusion)
local peek = Fusion.peek

local Round = ModuleUtil.New({})

local function set(name: string, v: any)
	local s = Store.Values[name]
	if s and peek(s) ~= v then s:set(v) end
end

function Round.StartAsync(self)
	Remote:GetEvent("RoundEvent"):OnClientEvent(function(t: any)
		if typeof(t) ~= "table" then return end
		if t.a == "Score" then
			set("sRoundScore", string.format("#%d OF %d  ·  %d PTS", t.rank or 1, t.n or 1, t.score or 0))
		elseif t.a == "Results" then
			Store.Values.tRoundResults:set(t)
		end
	end)

	local lastState = nil
	local acc = 0
	RunService.Heartbeat:Connect(function(dt: number)
		acc += dt
		if acc < 0.2 then return end
		acc = 0
		local no = workspace:GetAttribute("RoundNo")
		local state = workspace:GetAttribute("RoundState")
		local ends = workspace:GetAttribute("RoundEnds")
		if typeof(no) ~= "number" or typeof(ends) ~= "number" then return end
		local left = math.max(0, ends - workspace:GetServerTimeNow())
		if state == "Active" then
			if lastState == "Results" then
				-- new round: clear the board
				Store.Values.tRoundResults:set({})
				set("sRoundScore", "#1  ·  0 PTS")
			end
			set("sRoundTimer", string.format("ROUND %d  ·  %d:%02d", no, left // 60, math.floor(left % 60)))
			set("bFinalPush", left <= RoundConfig.FinalPush)
			set("sRoundNext", "")
		else
			set("sRoundTimer", string.format("ROUND %d  ·  RESULTS", no))
			set("bFinalPush", false)
			set("sRoundNext", string.format("NEXT ROUND IN %d", math.ceil(left)))
		end
		lastState = state
	end)
end

return Round
