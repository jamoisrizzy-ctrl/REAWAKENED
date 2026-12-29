-- Client ModuleScript. Each mount owns its clone and all generated effects.
local RunService = game:GetService("RunService")
local Gate = {}
local V = Vector3.new
local rgb = Color3.fromRGB
local tau = math.pi * 2
local sin, cos = math.sin, math.cos

-- Unscaled local AABB dimensions and centers from the Y-up FBX.
-- MeshParts use a box center, while Blender rotates around the vortex.
local layers = {
    { "Heart",   V(10.04,10.04,.67),       V(0,-.030,-.335),      .48, 3.14 },
    { "Veil",    V(8.4,8.4,.0078),         V(0,0,.04118),       -.26,-4.20 },
    { "Crown",   V(12.92054,12.91188,.0081),V(.04277,-.06906,.08915),.32,4.40 },
    { "Spirals", V(9.92979,9.57804,.06997),V(.34778,.02710,.13),-.42,-5.24 },
}

local function pin(part)
    part.Anchored = true
    part.CanCollide = false
    part.CanTouch = false
    part.CanQuery = false
    part.CastShadow = false
end

local function curve(a, b, c)
    return NumberSequence.new({
        NumberSequenceKeypoint.new(0, a),
        NumberSequenceKeypoint.new(.38, b),
        NumberSequenceKeypoint.new(1, c),
    })
end

local function polar(angle, r, z)
    return V(cos(angle)*r, sin(angle)*r, z)
end

local function attachment(part, position)
    local point = Instance.new("Attachment")
    point.Position = position
    point.Parent = part
    return point
end

-- Particles inherit rotation from the moving mesh. Each emitter points
-- inward in its own local frame, so no particles require per-frame Lua.
local function particles(parent, texture, tint, width, duration, speed)
    local e = Instance.new("ParticleEmitter")
    e.Texture = texture
    e.Color = ColorSequence.new(tint)
    e.LightEmission = 1
    e.LightInfluence = 0
    e.LockedToPart = true
    e.EmissionDirection = Enum.NormalId.Front
    e.Lifetime = NumberRange.new(duration*.65, duration)
    e.Speed = NumberRange.new(speed*.68, speed)
    e.SpreadAngle = Vector2.new(12,12)
    e.Size = curve(0,width,0)
    e.Transparency = curve(.55,.04,1)
    e.Rate = 0
    e.Parent = parent
    return e
end

local function buildDust(parts, radius, hot, edge, mote, wisp)
    local dust = {}
    for i=1,10 do
        local a = tau*i/10
        local p = polar(a,radius*1.09,radius*.16)
        local point = attachment(if i%2==0 then parts.Heart else parts.Crown, p)
        point.CFrame = CFrame.lookAt(p,V(0,0,p.Z),Vector3.zAxis)
        local spark = particles(point,mote,hot,.035*radius,1.1,radius*.76)
        local plume = particles(point,wisp,edge,.24*radius,.78,radius*.19)
        plume.Rotation = NumberRange.new(math.deg(a)+75,math.deg(a)+105)
        plume.RotSpeed = NumberRange.new(-75,75)
        plume.Transparency = curve(1,.74,1)
        local flash = particles(point,mote,hot,.056*radius,.32,radius*1.35)
        flash.EmissionDirection = Enum.NormalId.Back
        flash.SpreadAngle = Vector2.new(44,44)
        table.insert(dust,{spark,plume,flash})
    end
    return dust
end

-- Reuse line segments. Each bolt has a main channel and one fork.
local function buildBolt(part, tint)
    local points, beams = {}, {}
    for i=1,17 do
        points[i] = attachment(part,Vector3.zero)
        if i>1 then
            local b = Instance.new("Beam")
            b.Enabled = false
            b.Attachment0 = points[if i==13 then 5 else i-1]
            b.Attachment1 = points[i]
            b.Color = ColorSequence.new(tint)
            b.LightEmission = 1
            b.LightInfluence = 0
            b.FaceCamera = true
            b.Segments = 1
            b.Parent = part
            beams[i] = b
        end
    end
    return {points=points, beams=beams, nextAt=0, fadeAt=0, visible=false}
end

local function hideBolt(bolt)
    if bolt.visible then
        for _,b in pairs(bolt.beams) do b.Enabled = false end
        bolt.visible = false
    end
end

local function strike(bolt, rng, a, radius, t, u)
    local pitch = a+rng:NextNumber(-.83,.83)
    local turn = rng:NextNumber(-.7,.7)
    local step = radius*rng:NextNumber(.047,.095)
    local width = radius*.011*u*rng:NextNumber(.65,1.25)
    local p = polar(a,.89*radius,.103*radius)
    bolt.points[1].Position = p
    for i=2,17 do
        if i==13 then
            p = bolt.points[5].Position
            pitch += if rng:NextNumber()>.5 then 1 else -1
            step *= .78
            width *= .48
        end
        local k = if i<13 then (i-2)/11 else (i-13)/5
        local heading = pitch+turn*k+rng:NextNumber(-1.13,1.13)
        p += polar(heading,step*rng:NextNumber(.56,1.6),radius*rng:NextNumber(-.014,.014))
        bolt.points[i].Position = p
        local b = bolt.beams[i]
        b.Width0 = width*(1-k)
        b.Width1 = width*math.max(.04,1-k-.091)
        b.Enabled = true
    end
    bolt.visible = true
    bolt.fadeAt = t+rng:NextNumber(.055,.155)
    bolt.nextAt = bolt.fadeAt+rng:NextNumber(.018,.125)+(1-u)*.29
end

function Gate.mount(template, palette, frame, radius, textures)
    assert(RunService:IsClient(), "Call GateVFX from a LocalScript")
    assert(palette=="Blue" or palette=="Red", "Expected Blue or Red")
    assert(radius>=2 and radius<=250, "Radius in studs must be 2..250")
    textures = textures or {}
    local red = palette=="Red"
    local edge = if red then rgb(255,38,11) else rgb(41,157,255)
    local hot = if red then rgb(255,167,250) else rgb(150,238,255)
    local tint = {
        Heart=rgb(255,255,255), Crown=edge,
        Spirals=if red then rgb(255,147,84) else rgb(141,255,255),
        Veil=if red then rgb(201,86,255) else rgb(70,159,255),
    }
    local model = Instance.new("Model")
    model.Name = palette.."GateFX"
    local parts, angles = {}, {}
    for _,spec in ipairs(layers) do
        local name = spec[1]
        local source = template:FindFirstChild(name,true)
        assert(source and source:IsA("MeshPart"), "Missing MeshPart "..name)
        local part = source:Clone()
        local appearance = part:FindFirstChildOfClass("SurfaceAppearance")
        local map = textures[if name=="Heart" then palette.."Vortex" elseif name=="Spirals" then "Filament" else name]
            or (appearance and appearance.ColorMap~="" and appearance.ColorMap)
            or part.TextureID
        assert(map~="", "Missing image for "..name)
        part:ClearAllChildren()
        part.TextureID = map
        pin(part)
        part.Material = Enum.Material.Neon
        part.Color = tint[name]
        part.Parent = model
        parts[name] = part
        angles[name] = 0
    end
    local root = Instance.new("Part")
    pin(root)
    root.Name = "Center"
    root.Transparency = 1
    root.Size = V(.1,.1,.1)
    root.Parent = model
    model.PrimaryPart = root
    local light = Instance.new("PointLight")
    light.Color = edge
    light.Range = math.min(60,radius*2.3)
    light.Shadows = false
    light.Parent = root
    local dust = buildDust(parts,radius,hot,edge,textures.Mote or "rbxasset://textures/particles/sparkles_main.dds",
        textures.Filament or parts.Spirals.TextureID)
    local bolts, rocks = {}, {}
    for i=1,5 do bolts[i] = buildBolt(root,hot) end
    for i=1,12 do
        local rock = Instance.new("WedgePart")
        pin(rock)
        rock.Material = Enum.Material.Slate
        rock.Color = rgb(28,22,43)
        rock.Transparency = 1
        rock.Parent = model
        rocks[i] = rock
    end
    local rng = Random.new()
    local phase, target, t, nextBurst, nextDust = 0,0,0,.15,0
    local connection, disposed
    local api = {}
    function api:SetState(state)
        assert(state=="Stable" or state=="Unstable","Unknown gate state")
        target = if state=="Unstable" then 1 else 0
    end
    function api:SetFrame(value)
        frame = value
    end
    function api:Destroy()
        if disposed then return end
        disposed = true
        connection:Disconnect()
        model:Destroy()
    end

    local function update(dt)
        t += dt
        -- Reversing mid-ramp keeps both the current weight and angular phase.
        phase += math.clamp(target-phase,-dt*.5,dt*.5)
        local u = phase*phase*(3-2*phase)
        local base = frame*CFrame.Angles(0,math.pi,0)
        root.CFrame = base
        local camera = workspace.CurrentCamera
        local distance = if camera then (camera.CFrame.Position-frame.Position).Magnitude/radius else 0
        local near = distance<16
        local weight = if near then 1 elseif distance<35 then .35 else 0
        local pulse = sin(t*3.14)+u*(.6*sin(t*12)+.44*sin(t*17))
        local s = 1+.006*pulse+.026*u*sin(t*10)
        for _,spec in ipairs(layers) do
            local name = spec[1]
            local part = parts[name]
            angles[name] = (angles[name]+dt*(spec[4]+(spec[5]-spec[4])*u))%tau
            local x,y = 1,1
            if name=="Heart" then
                x,y = s,s+.033*u*sin(t*8)
            elseif name=="Crown" then
                x,y = s+.063*u*cos(t*12),s-.049*u*sin(t*11)
                part.Transparency = .35-.26*u-.06*pulse
            elseif name=="Spirals" then
                part.Transparency = math.clamp(.952-u*(.795+.14*pulse),.01,1)
            else
                part.Transparency = .72-.37*u
            end
            local scale = V(x,y,1)*(radius/5)
            local size = spec[2]*scale
            part.Size = V(size.X,size.Y,math.max(.001,size.Z))
            part.CFrame = base*CFrame.Angles(0,0,angles[name])*CFrame.new(spec[3]*scale)
        end
        light.Brightness = 2.2+.35*pulse+u*2.3
        light.Enabled = distance<35
        if t>=nextDust then
            nextDust=t+.1
            for _,emitters in ipairs(dust) do
                emitters[1].Rate = weight*(3.5+10.5*u)
                emitters[1].Speed = NumberRange.new(radius*(.04+.47*u),radius*(.14+.62*u))
                emitters[2].Rate = weight*u*1.7
            end
        end
        if t>=nextBurst then
            nextBurst = t+rng:NextNumber(.42,.82)
            if u>.12 and weight>0 then
                for _,emitters in ipairs(dust) do emitters[3]:Emit(math.floor(4*u*weight+.5)) end
            end
        end
        for i,bolt in ipairs(bolts) do
            if u<.06 or weight==0 or (not near and i>2) then
                hideBolt(bolt)
            elseif t>=bolt.nextAt then
                strike(bolt,rng,i*tau/5+rng:NextNumber(-.54,.54),radius,t,u)
            elseif t>=bolt.fadeAt then
                hideBolt(bolt)
            end
        end
        for i,rock in ipairs(rocks) do
            if near and u>.01 then
                local p = (i*.618034+t*(.4+.02*(i%6)))%1
                local a = i*2.4+angles.Heart+p*1.7
                local d = radius*(.01+.004*(i%4))
                rock.Size = V(d,d*.67,d*1.3)
                rock.Transparency = 1-u*math.min(1,6*p,6*(1-p))
                rock.CFrame = base*CFrame.new(polar(a,radius*(1.36-1.26*p),radius*(.07+.02*(i%5))))*CFrame.Angles(t*5,a,t*3)
            elseif rock.Transparency~=1 then
                rock.Transparency=1
            end
        end
    end
    update(0)
    model.Parent = workspace
    connection = RunService.RenderStepped:Connect(update)
    return api
end

return Gate
