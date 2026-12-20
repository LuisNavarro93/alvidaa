' Entry point: show the HomeScene and keep the channel alive until it closes
sub Main()
    obj_screen = CreateObject("roSGScreen")
    obj_port = CreateObject("roMessagePort")
    obj_screen.SetMessagePort(obj_port)
    obj_screen.CreateScene("HomeScene")
    obj_screen.Show()
    ' wait here until the user leaves the channel
    while true
        obj_msg = wait(0, obj_port)
        if type(obj_msg) = "roSGScreenEvent" and obj_msg.IsScreenClosed() then return
    end while
end sub
