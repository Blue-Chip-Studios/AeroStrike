--!strict
--[[
    RoundConfig: the core loop is now short ROUNDS in the shared arena (Dec 2026).
    The endless free-for-all gave sessions no shape: 3.6-min sessions, D1 2-7%, and 81% of
    mid-flight quitters had a healthy jet. A round gives a goal (beat the others / your best),
    a climax (final-minute double points), a payoff (results screen + rewards) and a natural
    "one more round" (streak bonus, next round in 15 s).

    Flow: Active (Length s) -> Results (ResultsSecs s, ceasefire, everyone keeps flying) -> next round.
    Score comes from the rewards players already earn (EconomyServer.OnReward keys below).
]]

return {
	Length = 480, -- 8-minute rounds
	FinalPush = 60, -- last minute: double points
	FinalPushMult = 2,
	ResultsSecs = 15, -- results screen + ceasefire, then the next round starts
	ScoreTick = 2, -- seconds between scoreboard pushes to clients
	TopShown = 5, -- names on the results board

	-- round points per reward (EconomyServer.OnReward key); anything not listed scores 0
	Points = {
		Kill = 100, -- another player
		BotKill = 60, -- AI pilot
		InterceptorKill = 50,
		BomberKill = 25,
		Assist = 30,
		MultiKill = 40,
		AceEvade = 20,
		SquadronCleared = 150,
		DestroyerSunk = 250,
		CanyonRun = 120,
		CanyonGold = 50,
		FortressShare = 150,
		FortressTopGun = 200,
		BountyClaim = 300,
	},

	-- end-of-round payout (banked cash via Economy:Reward "RoundResult")
	Payout = {
		Base = 150, -- for finishing a round you scored in
		PerPoint = 0.6, -- cash per round point
		Place = { 500, 300, 150 }, -- 1st / 2nd / 3rd (only with MinForPlaces+ scoring players)
		MinForPlaces = 2,
		StreakStep = 0.1, -- +10% per consecutive round finished this session...
		StreakMax = 0.5, -- ...up to +50%
		MinActiveSecs = 90, -- must have been in the round this long to get paid
	},
}
