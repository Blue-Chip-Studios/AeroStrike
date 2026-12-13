--!strict
--[[
    RoundServer: 8-minute rounds in the shared arena (RoundConfig).

    - Scores players from the rewards they already earn (Economy.OnReward), x2 in the final minute.
    - Publishes the round on workspace attributes (RoundNo, RoundState "Active"/"Results", RoundEnds = server time)
      so every client can draw the timer without traffic.
    - Pushes each player's score + rank and the top 5 every few seconds (RoundEvent "Score").
    - At the end: ceasefire for the results screen, pays out (base + points + place + streak),
      saves personal best (profile Rounds), sends RoundEvent "Results", then starts the next round.

    S->C RoundEvent { a = "Score", score, rank, n, top = {{n, s}} }
                    { a = "Results", no, rank, n, score, cash, xp, best, newBest, streak, top = {{n, s, you}} }
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local ModuleUtil = require(ReplicatedStorage.Shared.ModuleUtil)
local Remote = require(ReplicatedStorage.BCDKShared.Remote)
local RoundConfig = require(ReplicatedStorage.Config.RoundConfig)
local mProfile = require(ServerStorage.BCDKServer.SMProfile)

local Round = ModuleUtil.New({
	No = 0,
	State = "Active",
	Ends = 0,
})

local Economy: any, Analytics: any
local oEvent
local tScore: { [Player]: number } = {}
local tJoinedRound: { [Player]: number } = {} -- server time they entered the current round
local tStreak: { [Player]: number } = {} -- consecutive rounds finished this session

local function now(): number return workspace:GetServerTimeNow() end

local function publish()
	workspace:SetAttribute("RoundNo", Round.No)
	workspace:SetAttribute("RoundState", Round.State)
	workspace:SetAttribute("RoundEnds", Round.Ends)
	workspace:SetAttribute("Ceasefire", Round.State == "Results")
end

local function ranking(): { { p: Player, s: number } }
	local list = {}
	for p, s in pairs(tScore) do
		if p.Parent then table.insert(list, { p = p, s = s }) end
	end
	table.sort(list, function(a, b)
		if a.s ~= b.s then return a.s > b.s end
		return a.p.UserId < b.p.UserId
	end)
	return list
end

local function topList(list: { { p: Player, s: number } }, you: Player?): { any }
	local top = {}
	for i = 1, math.min(#list, RoundConfig.TopShown) do
		table.insert(top, { n = list[i].p.DisplayName, s = list[i].s, you = list[i].p == you })
	end
	return top
end

local function pushScores()
	local list = ranking()
	for i, e in ipairs(list) do
		oEvent:FireClient(e.p, { a = "Score", score = e.s, rank = i, n = #list, top = topList(list, e.p) })
	end
end

local function startRound()
	Round.No += 1
	Round.State = "Active"
	Round.Ends = now() + RoundConfig.Length
	for _, p in ipairs(Players:GetPlayers()) do
		tScore[p] = 0
		tJoinedRound[p] = now()
	end
	publish()
	pushScores()
end

local function endRound()
	Round.State = "Results"
	Round.Ends = now() + RoundConfig.ResultsSecs
	publish()
	local P = RoundConfig.Payout
	local list = ranking()
	local scoring = 0
	for _, e in ipairs(list) do if e.s > 0 then scoring += 1 end end
	for i, e in ipairs(list) do
		local p = e.p
		local active = now() - (tJoinedRound[p] or now())
		local paid = e.s > 0 and active >= P.MinActiveSecs
		local cash, xp, newBest, best = 0, 0, false, 0
		if paid then
			tStreak[p] = (tStreak[p] or 0) + 1
			local streakMult = 1 + math.min(P.StreakMax, P.StreakStep * (tStreak[p] - 1))
			local place = if scoring >= P.MinForPlaces then (P.Place[i] or 0) else 0
			cash = math.floor((P.Base + e.s * P.PerPoint + place) * streakMult)
			-- Reward applies group / event cash multipliers: show what was actually paid
			cash = Economy:Reward(p, "RoundResult", { Bank = true, Cash = cash, Label = `ROUND {Round.No}: #{i} OF {#list}` }) or cash
			xp = 150
			-- personal best + stats
			local r = mProfile:GetAsync(p, "Rounds") or {}
			best = r.Best or 0
			if e.s > best then
				newBest = true
				Economy:Reward(p, "RoundBest", { Label = "NEW PERSONAL BEST!" })
				xp += 100
			end
			Economy:SetProfileKey(p, "Rounds", function(v)
				v = v or {}
				v.Played = (v.Played or 0) + 1
				if i == 1 and scoring >= P.MinForPlaces then v.Wins = (v.Wins or 0) + 1 end
				if e.s > (v.Best or 0) then v.Best = e.s end
				return v
			end)
			best = math.max(best, e.s)
			Analytics:Log(p, "round_end", { rank = i, n = #list, score = e.s, streak = tStreak[p] })
			if newBest then Analytics:Log(p, "round_best") end
			if i == 1 and scoring >= P.MinForPlaces then Analytics:Log(p, "round_win") end
		else
			tStreak[p] = 0 -- sat this one out (joined late or never scored): the streak restarts
		end
		oEvent:FireClient(p, { a = "Results", no = Round.No, rank = i, n = #list, score = e.s, cash = cash, xp = xp,
			best = best, newBest = newBest, streak = tStreak[p] or 0, paid = paid, top = topList(list, p) })
	end
end

function Round.AddPoints(self, p: Player, pts: number)
	if self.State ~= "Active" or pts <= 0 or not p.Parent then return end
	local mult = if self.Ends - now() <= RoundConfig.FinalPush then RoundConfig.FinalPushMult else 1
	tScore[p] = (tScore[p] or 0) + math.floor(pts * mult)
end

-- Studio QA (DebugServer): jump the clock
function Round.QASetLeft(self, secs: number)
	self.Ends = now() + secs
	publish()
	return `{self.State} round {self.No}, {secs}s left`
end
function Round.QAScore(self, p: Player): number return tScore[p] or 0 end

function Round.StartAsync(self)
	Economy = require(ServerStorage.ServerModules.EconomyServer)
	Analytics = require(ServerStorage.ServerModules.AnalyticsServer)
	oEvent = Remote:GetEvent("RoundEvent")

	Economy.OnReward.Event:Connect(function(p: Player, key: string)
		local pts = RoundConfig.Points[key]
		if pts then Round:AddPoints(p, pts) end
	end)

	startRound()
	task.spawn(function()
		local lastPush = 0
		while true do
			task.wait(0.5)
			local t = now()
			if Round.State == "Active" then
				if t >= Round.Ends then
					endRound()
				elseif t - lastPush >= RoundConfig.ScoreTick then
					lastPush = t
					pushScores()
				end
			elseif t >= Round.Ends then
				startRound()
			end
		end
	end)
end

function Round.PlayerAdded(self, p: Player)
	tScore[p] = 0
	tJoinedRound[p] = now()
	tStreak[p] = 0
end

function Round.PlayerRemoving(self, p: Player)
	tScore[p], tJoinedRound[p], tStreak[p] = nil, nil, nil
end

return Round
