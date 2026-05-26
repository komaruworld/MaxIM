from userbot import utils
from userbot.manager import Module, command

class HelpModule(Module):
    """Provides a dynamic help directory of all loaded modules and commands."""
    @command(name="help", prefix=".")
    async def help_cmd(self, event):
        if not event.is_self:
            return
            
        args = event.text.strip().split()
        manager = self.client.plugin_manager
        prefix = manager.get_prefix()
        
        # If a specific command help is requested, e.g. `.help ping`
        if len(args) > 1:
            target = args[1].lower()
            if target.startswith(prefix):
                target = target[len(prefix):]
                
            method = manager.command_methods.get(target)
            if method:
                doc = method.__doc__ or self.t("common.no_description")
                response = (
                    self.t("help.command", command=utils.escape_html(prefix + target))
                    + "\n"
                    + f"📝 <b>{self.t('help.details')}:</b> <i>{utils.escape_html(doc.strip())}</i>"
                )
                await event.edit(response)
                return
            else:
                await event.edit(self.t("help.not_found", command=utils.escape_html(target)))
                return
                
        # Standard .help: list all modules and their commands
        response_lines = [self.t("help.title") + "\n"]
        
        for mod in manager.get_visible_modules():
            mod_name = mod.__class__.__name__.replace("Module", "")
            mod_doc = mod.__doc__ or self.t("common.no_description")
            response_lines.append(
                f"📦 <b>{utils.escape_html(mod_name)}</b> - <i>{utils.escape_html(mod_doc.strip())}</i>"
            )
            
            # Find commands registered by this module
            mod_cmds = []
            for command_name, method in manager.command_methods.items():
                if method.__self__ == mod:
                    mod_cmds.append(prefix + command_name)
                    
            if mod_cmds:
                response_lines.append("  • <code>" + ", ".join(mod_cmds) + "</code>")
            response_lines.append("") # Spacer
            
        await event.edit("\n".join(response_lines).strip())
