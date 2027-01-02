--!strict
-- Damped spring solved in closed form, so the result is the same at 20, 60 or 240 FPS and it can never explode.
-- Works on numbers and Vector3. frequency is in Hz. damping: 1 settles without overshoot, below 1 rebounds.
local Spring = {}
Spring.__index = Spring

export type Spring<T> = {
	position: T,
	velocity: T,
	target: T,
	frequency: number,
	damping: number,
	step: (self: Spring<T>, dt: number, targetVelocity: T?) -> T,
	kick: (self: Spring<T>, peak: T) -> (),
	snap: (self: Spring<T>, value: T) -> T,
}

local TAU = math.pi * 2

function Spring.new<T>(initial: T, frequency: number, damping: number?): Spring<T>
	local value = initial :: any
	return setmetatable({
		position = value,
		velocity = value * 0,
		target = value,
		frequency = frequency,
		damping = damping or 1,
	}, Spring) :: any
end

-- Response coefficients: x' = x * xx + v * xv, v' = x * vx + v * vv
local function solve(w: number, d: number, dt: number): (number, number, number, number)
	if d < 0.9999 then
		local c = math.sqrt(1 - d * d)
		local decay = math.exp(-d * w * dt)
		local cos, sin = math.cos(w * c * dt), math.sin(w * c * dt)
		return decay * (cos + d / c * sin), decay * sin / (w * c), -decay * sin * w / c, decay * (cos - d / c * sin)
	elseif d <= 1.0001 then
		local decay = math.exp(-w * dt)
		return decay * (1 + w * dt), decay * dt, -decay * w * w * dt, decay * (1 - w * dt)
	end
	local root = math.sqrt(d * d - 1)
	local a, b = -w * (d - root), -w * (d + root)
	local ea, eb = math.exp(a * dt), math.exp(b * dt)
	local span = a - b
	return (a * eb - b * ea) / span, (ea - eb) / span, a * b * (eb - ea) / span, (a * ea - b * eb) / span
end
Spring.solve = solve

-- targetVelocity removes the steady lag behind a target that is moving at a known speed.
function Spring.step(self: any, dt: number, targetVelocity: any?)
	if dt <= 0 then
		return self.position
	end
	local xx, xv, vx, vv = solve(self.frequency * TAU, self.damping, dt)
	local target = self.target
	local x, v
	if targetVelocity then
		x = self.position - (target - targetVelocity * dt)
		v = self.velocity - targetVelocity
		self.position = target + x * xx + v * xv
		self.velocity = targetVelocity + x * vx + v * vv
	else
		x, v = self.position - target, self.velocity
		self.position = target + x * xx + v * xv
		self.velocity = x * vx + v * vv
	end
	return self.position
end

-- Adds the velocity that makes a resting spring peak at exactly this displacement.
function Spring.kick(self: any, peak: any)
	local w, d = self.frequency * TAU, math.min(self.damping, 1)
	local gain = math.exp(1)
	if d < 0.9999 then
		gain = math.exp(d * math.acos(d) / math.sqrt(1 - d * d))
	end
	self.velocity += peak * (w * gain)
end

function Spring.snap(self: any, value: any)
	self.position, self.target, self.velocity = value, value, value * 0
	return value
end

return Spring
