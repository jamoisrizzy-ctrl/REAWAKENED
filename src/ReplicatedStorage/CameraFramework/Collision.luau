--!strict
-- Keeps the lens out of geometry. Pulls in at once when blocked, waits, then eases back out, which stops zoom flicker.
local Config = require(script.Parent.Config)
local Settings = Config.Collision

local Collision = {}
Collision.__index = Collision
export type Collision = typeof(setmetatable(
	{} :: {
		params: RaycastParams, character: Instance?, ignored: number, limit: number, soft: number, hold: number, side: number,
		whisker: { number }, shoulder: number, blocked: boolean,
	},
	Collision
))

function Collision.new(): Collision
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.RespectCanCollide = true
	params.IgnoreWater = true
	return setmetatable({
		params = params, character = nil :: Instance?, ignored = 0, limit = math.huge, soft = 1, hold = 0, side = 1,
		whisker = { math.huge, math.huge }, shoulder = 1, blocked = false,
	}, Collision)
end

function Collision.setCharacter(self: Collision, character: Instance?)
	self.character = character
	self.params.FilterDescendantsInstances = if character then { character } else {}
	self.ignored = 0
	self:reset()
end

function Collision.reset(self: Collision)
	self.limit, self.soft, self.hold, self.shoulder = math.huge, 1, 0, 1
	self.whisker[1], self.whisker[2] = math.huge, math.huge
end

-- Whatever stops the player stops the camera, seen or not: the city's walls are invisible colliders behind their meshes.
-- People do not, unless boss-sized, and neither does anything tagged CameraIgnore.
local function seeThrough(part: Instance): boolean
	if not part:IsA("BasePart") then
		return false
	end
	if part:HasTag(Config.Tags.Ignore) then
		return true
	end
	local model = part:FindFirstAncestorOfClass("Model")
	return model ~= nil and model:FindFirstChildOfClass("Humanoid") ~= nil and part.Size.Magnitude < Settings.LargeLimb
end

local function exclude(self: Collision, part: Instance)
	if self.ignored >= Settings.MaxIgnored then -- forget old entries instead of growing forever
		self.params.FilterDescendantsInstances = if self.character then { self.character } else {}
		self.ignored = 0
	end
	self.params:AddToFilter(part)
	self.ignored += 1
end

-- Nearest solid hit along a direction. radius 0 uses a plain ray.
function Collision.cast(self: Collision, origin: Vector3, direction: Vector3, radius: number): RaycastResult?
	for _ = 1, 5 do
		local hit = if radius > 0
			then workspace:Spherecast(origin, radius, direction, self.params)
			else workspace:Raycast(origin, direction, self.params)
		if not hit or not seeThrough(hit.Instance) then
			return hit
		end
		exclude(self, hit.Instance)
	end
	return nil
end

-- Spherecasts skip anything they already touch at the start, so a wall against the player needs a plain ray as well.
local function sweep(self: Collision, origin: Vector3, direction: Vector3, radius: number): RaycastResult?
	return self:cast(origin, direction, radius) or self:cast(origin, direction, 0)
end

-- A lamp post crossing the view is ignored: thin, with clear sight on both sides.
local function isThin(self: Collision, pivot: Vector3, arm: Vector3, right: Vector3, hit: RaycastResult): boolean
	local length, along = arm.Magnitude, arm.Unit
	local contact = hit.Position - pivot
	local front = math.clamp(contact:Dot(along), 0, length)
	local back = self:cast(pivot + arm, -arm, 0)
	local behind = if back then back.Distance else length - front -- no centre hit: only the edge was grazed
	local thickness = (length - front - behind) * math.sqrt(1 - along.Y * along.Y) -- a steep view makes a post look thicker
	if thickness > Settings.ThinThickness or behind < Settings.ThinClearance then
		return false
	end
	-- Feelers run beside the obstacle, parallel to the view and centred on the contact, so one right behind the player still fits between them.
	local across = contact:Dot(right)
	local past = along * (front + Settings.ThinThickness)
	for _, side in { across - Settings.ThinSpread, across + Settings.ThinSpread } do
		if self:cast(pivot, right * side, 0) or self:cast(pivot + right * side, past, 0) then
			return false
		end
	end
	return true
end

-- head: a point that is always inside free space. pivot: where the shot would like to hang from.
-- motion (studs/s) and spin (radians/s) let it ease in ahead of a wall the camera is about to swing behind.
-- Returns the safe pivot and the safe distance along back.
function Collision.solve(
	self: Collision, head: Vector3, pivot: Vector3, back: Vector3, right: Vector3, distance: number, motion: Vector3, spin: number, dt: number
): (Vector3, number)
	-- 1. Shoulder: never push the pivot through a wall beside the player.
	local reach = pivot - head
	local length = reach.Magnitude
	if length > 0.05 then
		local hit = sweep(self, head, reach, Settings.PivotRadius)
		local allowed = if hit then math.clamp((hit.Distance - 0.05) / length, 0, 1) else 1
		if allowed < self.shoulder then
			self.shoulder = allowed
		else
			self.shoulder += (allowed - self.shoulder) * (1 - math.exp(-dt * Settings.ShoulderRecover))
		end
		pivot = head + reach * self.shoulder
	end

	-- 2. Arm: hard limit from the wall behind the lens.
	local arm = back * distance
	local hit = sweep(self, pivot, arm, Settings.Radius)
	if hit and distance > Settings.ThinClearance and isThin(self, pivot, arm, right, hit) then
		hit = nil
	end
	self.blocked = hit ~= nil
	if hit then
		local allowed = math.max(hit.Distance, Settings.MinDistance)
		if allowed <= self.limit then
			self.limit, self.hold = allowed, Settings.HoldTime
		elseif self.hold > 0 then
			self.hold -= dt
		else
			self.limit += (allowed - self.limit) * (1 - math.exp(-dt * Settings.Recover))
		end
	elseif self.limit < math.huge then
		if self.hold > 0 then
			self.hold -= dt
		else
			self.limit += (distance + 0.5 - self.limit) * (1 - math.exp(-dt * Settings.Recover))
			if self.limit >= distance then
				self.limit = math.huge
			end
		end
	end

	-- 3. Whiskers: one ray per frame to either side eases the camera in before a corner forces it.
	self.side = 3 - self.side
	local lean = right * (if self.side == 1 then 1 else -1) * (distance * Settings.WhiskerSpread)
	local feeler = self:cast(pivot, arm + lean, 0)
	self.whisker[self.side] = if feeler then feeler.Distance else math.huge
	local near = math.min(self.whisker[1], self.whisker[2])
	local softGoal = if near < distance then (near + (distance - near) * Settings.WhiskerSlack) / distance else 1

	-- 4. Foresight: the same arm, a moment from now.
	local step = motion * Settings.ForesightSeconds
	local turn = math.clamp(spin * Settings.ForesightSeconds, -Settings.ForesightTurn, Settings.ForesightTurn)
	if step.Magnitude > 0.5 or math.abs(turn) > 0.05 then
		local ahead = pivot
		if step.Magnitude > 0.5 then
			local stop = self:cast(pivot, step, 0)
			ahead += if stop then step * math.max(stop.Distance - Settings.Radius, 0) / step.Magnitude else step
		end
		local future = CFrame.fromAxisAngle(Vector3.yAxis, turn):VectorToWorldSpace(arm)
		local wall = self:cast(ahead, future, Settings.Radius)
		if wall and not isThin(self, ahead, future, right, wall) then
			softGoal = math.min(softGoal, math.max(wall.Distance, Settings.MinDistance) / distance)
		end
	end
	local rate = if softGoal < self.soft then Settings.SoftIn else Settings.Recover
	self.soft += (softGoal - self.soft) * (1 - math.exp(-dt * rate))
	local result = math.min(distance * self.soft, self.limit)
	return pivot, math.max(result, math.min(Settings.MinDistance, distance))
end

-- Stops a move from a known clear point before it enters a wall. Last line of defence after bob and shake have moved the lens.
function Collision.guard(self: Collision, from: Vector3, to: Vector3, radius: number?): Vector3
	local move = to - from
	local length = move.Magnitude
	if length < 0.01 then
		return to
	end
	local hit = sweep(self, from, move * ((length + 0.2) / length), radius or 0)
	return if hit then from + move * math.clamp((hit.Distance - 0.2) / length, 0, 1) else to
end

return Collision
