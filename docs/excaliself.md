# Excaliself: share a whiteboard with a client

Open [draw.dinnizer.com](https://draw.dinnizer.com/) and sign in to Excaliself.
Guests can join a shared drawing from their browser without an account,
Tailscale, or the household login.

## Before the session

1. Create or open a drawing for the client. Check the entire canvas for
   anything you wouldn't want them to see.
2. Click **Share**. On a private drawing, choose **Anyone with the link**.
   For a drawing in a team space, create a **guest link**; the member link is
   for people already in that space.
3. Under **People with the link**, choose **Can edit** to collaborate or
   **Can view** to present. Editing is the default. Viewers can still export
   the drawing or save an image.
4. Copy the link from **Share** and open it in a private browser window to
   check the guest experience. Guests pick a display name. Send the link from
   the dialog to the client.

You can keep the drawing open and edit together in real time. If you switch
the link from edit to view during the session, the change applies to guests
who already have it open.

## After the session

In **Share**, click **Stop sharing** to revoke the link. Use **Regenerate link**
if you need a replacement; the old URL stops working. A link can be forwarded,
and revoking it cannot recall exported copies. Team members keep their
existing access when the guest link is revoked.

If a client lands on a sign-in screen, test the exact link they received in a
private window and check that it allows guests. If the site itself responds
with **Whiteboard setup in progress**, the proxy is waiting for an owner account
to exist; changing the invite link will not fix that.

See the [upstream sharing manual](https://excaliself.com/docs/sharing/) for
collaboration limits and more about team drawings.
